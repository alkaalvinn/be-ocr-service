import pytesseract
import cv2
import numpy as np
from PIL import Image
import re
from typing import Dict, List, Tuple, Optional
from datetime import datetime

class ImprovedOCRProcessor:
    """
    Improved OCR Processor dengan better layout understanding untuk struk pembayaran
    Focus pada struktur: nama resto -> items -> totals
    """

    def __init__(self):
        # Configure tesseract paths for Windows
        pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

        # Multiple PSM modes for different layouts
        self.psm_configs = {
            'dense': r'--oem 3 --psm 6',  # Dense text
            'sparse': r'--oem 3 --psm 11',  # Sparse text
            'single_column': r'--oem 3 --psm 4'  # Single column
        }

        # Enhanced keywords for better detection
        self.merchant_patterns = [
            # All caps restaurant names
            r'^([A-Z][A-Z\s\-\&\.]{5,30})$',
            # Mixed case with restaurant type
            r'^([A-Za-z][A-Za-z\s\-\&\.]{3,25})\s+(RESTAURANT|CAFE|COFFEE|KEDAI|WARUNG|RUMAH MAKAN|TOKO)$',
            # Indonesian restaurants
            r'^(RUMAH MAKAN|WARUNG|KEDAI|TOKO)\s+([A-Za-z\s\-\&\.]+)$',
            # Common cafe/restaurant patterns
            r'^([A-Za-z][A-Za-z\s\-\&\.]+?)\s+(CAFÉ|CAFE|COFFEE|KITCHEN|BAR|BAKERY)$',
        ]

        self.item_patterns = [
            # Description + Qty + Price (most common)
            r'^([A-Za-z\s\-\&\.]+?)\s+(\d+)\s+([\d,\.]+)$',
            # Qty x Description + Price
            r'^(\d+)[xX]\s*([A-Za-z\s\-\&\.]+?)\s+([\d,\.]+)$',
            # Description + Price (quantity assumed 1)
            r'^([A-Za-z\s\-\&\.]+?)\s+([\d,\.]+)$',
            # Numbers at beginning (Qty) + Description + Price
            r'^(\d+)\s+([A-Za-z\s\-\&\.]+?)\s+([\d,\.]+)$',
        ]

        self.total_patterns = {
            'subtotal': [
                r'SUB\s*TOTAL\s+([\d,\.]+)',
                r'SUBTOTAL\s+([\d,\.]+)',
                r'JUMLAH\s+([\d,\.]+)',
            ],
            'tax': [
                r'TAX\s*PPN\s*\d+%?\s+([\d,\.]+)',  # "Tax PPN 11% 11.660"
                r'PAJAK\s*PPN\s*\d+%?\s+([\d,\.]+)',
                r'TAX\s+PPN\s+([\d,\.]+)',  # "Tax PPN 11.660"
                r'PPN\s+([\d,\.]+)',  # "PPN 11.660"
                r'VAT\s+([\d,\.]+)',
            ],
            'service_charge': [
                r'SERVICE\s+CHARGE\s+\d+%\s+([\d,\.]+)',  # "Service Charge 10% 10.600"
                r'SERVICE\s+CHARGE\s+([\d,\.]+)',
                r'SERVICE\s*\d+%\s+([\d,\.]+)',
            ],
            'total': [
                r'TOTAL\s+([\d,\.]+)',
                r'GRAND\s+TOTAL\s+([\d,\.]+)',
            ]
        }

        self.exclude_keywords = {
            'items': [
                'total', 'subtotal', 'tax', 'pajak', 'service', 'layanan', 'charge',
                'bayar', 'jumlah', 'amount', 'due', 'cash', 'change', 'kembali',
                'terima kasih', 'thank you', 'alamat', 'address', 'telp', 'phone'
            ],
            'merchant': [
                'alamat', 'address', 'telp', 'phone', 'no', 'receipt', 'struk'
            ]
        }

    def preprocess_image(self, image_path: str) -> List[np.ndarray]:
        """
        Multiple preprocessing approaches untuk berbagai jenis struk
        Returns list of processed images
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Cannot read image: {image_path}")

        processed_images = []

        # Approach 1: Standard grayscale + threshold
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        # Multiple threshold methods
        thresh_adaptive = cv2.adaptiveThreshold(enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
        thresh_otsu = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

        processed_images.extend([thresh_adaptive, thresh_otsu])

        # Approach 2: Denoised version
        denoised = cv2.fastNlMeansDenoising(thresh_adaptive, None, 10, 7, 21)
        processed_images.append(denoised)

        return processed_images

    def extract_text_with_multiple_approaches(self, processed_images: List[np.ndarray]) -> List[Dict]:
        """
        Extract text using multiple PSM modes and return best results
        """
        all_results = []

        for i, processed_img in enumerate(processed_images):
            for psm_name, config in self.psm_configs.items():
                try:
                    text = pytesseract.image_to_string(processed_img, lang='eng+ind', config=config)

                    result = {
                        'approach': f"method_{i}_{psm_name}",
                        'text': text.strip(),
                        'lines': [line.strip() for line in text.split('\n') if line.strip()],
                        'config': config
                    }
                    all_results.append(result)
                except Exception as e:
                    continue

        return all_results

    def extract_merchant_name_smart(self, lines: List[str]) -> str:
        """
        Smart merchant name detection from top lines
        """
        if not lines:
            return "Unknown Merchant"

        # Focus on first 5-8 lines for merchant name
        top_lines = lines[:8]

        candidates = []

        for line in top_lines:
            line = line.strip()

            # Skip if contains exclude keywords
            if any(keyword in line.lower() for keyword in self.exclude_keywords['merchant']):
                continue

            # Skip if too short or too long
            if len(line) < 4 or len(line) > 50:
                continue

            # Skip if mostly numbers
            if sum(c.isdigit() for c in line) > len(line) * 0.3:
                continue

            # Check patterns
            for pattern in self.merchant_patterns:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    # Extract the merchant name from groups
                    if match.groups():
                        merchant_name = match.groups()[0] if len(match.groups()) == 1 else match.groups()[1]
                        if len(merchant_name.strip()) > 3:
                            candidates.append(merchant_name.strip())

        # Choose best candidate
        if candidates:
            # Prefer longer names (usually more descriptive)
            candidates.sort(key=len, reverse=True)
            return candidates[0].title()

        # Fallback: first substantial line
        for line in top_lines:
            line = line.strip()
            if len(line) > 5 and not any(char.isdigit() for char in line):
                return line.title()

        return "Unknown Merchant"

    def extract_items_smart(self, lines: List[str]) -> List[Dict]:
        """
        Smart item extraction with better pattern recognition
        """
        items = []

        # Look for items in middle section (after merchant, before totals)
        # Skip first few lines (merchant) and last few lines (totals)
        middle_start = 3
        middle_end = max(5, len(lines) - 8)
        item_lines = lines[middle_start:middle_end]

        for line in item_lines:
            line = line.strip()

            # Skip if contains total/tax keywords
            if any(keyword in line.lower() for keyword in self.exclude_keywords['items']):
                continue

            # Skip if too short
            if len(line) < 5:
                continue

            # Try all item patterns
            for pattern in self.item_patterns:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    groups = match.groups()

                    try:
                        if len(groups) == 3:
                            # Description, quantity, price
                            description = groups[0].strip()
                            quantity = int(groups[1])
                            price = self.parse_price(groups[2])
                        elif len(groups) == 2:
                            # Description, price (or quantity, description, price)
                            if groups[0].isdigit():
                                quantity = int(groups[0])
                                description = groups[1].strip()
                                price = self.parse_price(groups[1])
                            else:
                                description = groups[0].strip()
                                quantity = 1
                                price = self.parse_price(groups[1])
                        else:
                            continue

                        # Validate
                        if description and len(description) > 2 and price > 0:
                            items.append({
                                'description': description,
                                'quantity': quantity,
                                'price': price,
                                'total': quantity * price
                            })
                            break  # Found pattern, move to next line
                    except (ValueError, IndexError):
                        continue

        return items

    def extract_totals_smart(self, lines: List[str]) -> Dict:
        """
        Smart totals extraction from bottom section
        """
        result = {
            'subtotal': 0,
            'service_charge': 0,
            'tax': 0,
            'tax_percentage': 0,
            'total': 0
        }

        # Focus on last 10-15 lines for totals
        bottom_lines = lines[-15:] if len(lines) > 15 else lines

        text_content = '\n'.join(bottom_lines)

        # Extract each type of total
        for key, patterns in self.total_patterns.items():
            for pattern in patterns:
                matches = re.findall(pattern, text_content, re.IGNORECASE)
                if matches:
                    try:
                        # Take the last match (usually the final amount)
                        value = self.parse_price(matches[-1])
                        result[key] = value
                        break
                    except ValueError:
                        continue

        # Try to detect tax percentage
        tax_percentage_patterns = [
            r'TAX\s*(\d+)%',
            r'PAJAK\s*(\d+)%',
            r'PPN\s*(\d+)%',
            r'VAT\s*(\d+)%',
        ]

        for pattern in tax_percentage_patterns:
            match = re.search(pattern, text_content, re.IGNORECASE)
            if match:
                try:
                    result['tax_percentage'] = int(match.group(1))
                    break
                except ValueError:
                    continue

        # Calculate missing values
        if result['total'] == 0:
            result['total'] = result['subtotal'] + result['service_charge'] + result['tax']

        # Validate totals consistency
        calculated_total = result['subtotal'] + result['service_charge'] + result['tax']
        if result['total'] > 0 and abs(calculated_total - result['total']) > 100:
            # Use calculated total if big difference
            result['total'] = calculated_total

        return result

    def extract_date_time_smart(self, lines: List[str]) -> Dict:
        """
        Smart date/time extraction
        """
        date_patterns = [
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(\d{4}[/-]\d{1,2}[/-]\d{1,2})',
            r'(\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})',
            r'(\d{1,2}\s+(Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember)\s+\d{2,4})',
        ]

        time_patterns = [
            r'(\d{1,2}:\d{2}\s*(AM|PM|am|pm))',
            r'(\d{1,2}:\d{2})',
        ]

        date_found = None
        time_found = None

        text_content = '\n'.join(lines[:10])  # Check first 10 lines

        for pattern in date_patterns:
            match = re.search(pattern, text_content, re.IGNORECASE)
            if match:
                date_found = match.group(1)
                break

        for pattern in time_patterns:
            match = re.search(pattern, text_content, re.IGNORECASE)
            if match:
                time_found = match.group(1)
                break

        return {'date': date_found, 'time': time_found}

    def parse_price(self, price_str: str) -> float:
        """
        Parse price string with various formats
        Indonesian format: 35.000 means 35000, not 35.000
        """
        if not price_str:
            return 0.0

        # Remove currency symbols and spaces
        cleaned = re.sub(r'[^\d,\.]', '', price_str)

        if not cleaned:
            return 0.0

        # Indonesian format handling
        # 35.000 -> 35000 (thousands separator)
        # 35.000,00 -> 35000.00 (thousands + decimal)
        # 35,000 -> 35000 (alternative thousands separator)
        # 35,00 -> 35.00 (decimal separator)

        if cleaned.count('.') == 1 and cleaned.count(',') == 0:
            # Could be 35.000 (Indonesian thousands) OR 35.00 (Western decimal)
            # Check if it's likely Indonesian format (thousands separator)
            parts = cleaned.split('.')
            if len(parts[0]) <= 3 and len(parts[1]) == 3:
                # Likely Indonesian: 35.000 -> 35000
                cleaned = cleaned.replace('.', '')
            else:
                # Likely Western decimal: 35.00 -> 35.00
                pass  # Keep as is
        elif cleaned.count('.') > 1 and cleaned.count(',') == 0:
            # Indonesian thousands: 35.000.000 -> 35000000
            cleaned = cleaned.replace('.', '')
        elif cleaned.count(',') == 1 and cleaned.count('.') == 0:
            # Could be 35,000 (thousands) OR 35,00 (decimal)
            parts = cleaned.split(',')
            if len(parts[1]) == 3:
                # Likely thousands: 35,000 -> 35000
                cleaned = cleaned.replace(',', '')
            else:
                # Likely decimal: 35,00 -> 35.00
                cleaned = cleaned.replace(',', '.')
        elif cleaned.count('.') > 1 and cleaned.count(',') == 1:
            # Format: 35.000,00 -> 35000.00
            cleaned = cleaned.replace('.', '').replace(',', '.')
        elif cleaned.count(',') > 1 and cleaned.count('.') == 0:
            # Format: 35,000,000 -> 35000000
            cleaned = cleaned.replace(',', '')

        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    def process_receipt(self, image_path: str, languages: List[str] = None) -> Dict:
        """
        Main processing function with improved OCR
        """
        if languages is None:
            languages = ['eng', 'ind']

        try:
            # Preprocess image with multiple approaches
            processed_images = self.preprocess_image(image_path)

            # Extract text with multiple PSM modes
            all_results = self.extract_text_with_multiple_approaches(processed_images)

            if not all_results:
                return self.get_empty_result()

            # Choose best result (most lines with content)
            best_result = max(all_results, key=lambda x: len([l for l in x['lines'] if len(l) > 3]))
            lines = best_result['lines']

            # Extract structured information
            merchant = self.extract_merchant_name_smart(lines)
            date_time = self.extract_date_time_smart(lines)
            items = self.extract_items_smart(lines)
            totals = self.extract_totals_smart(lines)

            return {
                'merchant': merchant,
                'date_time': date_time,
                'items': items,
                'totals': totals,
                'raw_text': best_result['text'],
                'lines': lines,
                'ocr_method': best_result['approach'],
                'processing_timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            print(f"[ERROR] OCR processing failed: {str(e)}")
            return self.get_empty_result()

    def get_empty_result(self) -> Dict:
        """
        Return empty result structure
        """
        return {
            'merchant': 'Unknown Merchant',
            'date_time': {'date': None, 'time': None},
            'items': [],
            'totals': {
                'subtotal': 0,
                'service_charge': 0,
                'tax': 0,
                'tax_percentage': 0,
                'total': 0
            },
            'raw_text': '',
            'lines': [],
            'ocr_method': 'failed',
            'processing_timestamp': datetime.now().isoformat()
        }