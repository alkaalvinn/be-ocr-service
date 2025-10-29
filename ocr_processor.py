import pytesseract
import cv2
import numpy as np
from PIL import Image
import re
from typing import Dict, List, Tuple, Optional

class OCRProcessor:
    """
    OCR Processor untuk ekstraksi informasi dari struk pembayaran
    Mendukung bahasa Inggris dan Indonesia
    """

    def __init__(self):
        # Configure tesseract paths for Windows
        pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

        # Custom tesseract configuration
        self.custom_config = r'--oem 3 --psm 6'

        # Keywords in multiple languages
        self.merchant_keywords = {
            'en': ['RESTAURANT', 'CAFE', 'COFFEE', 'SHOP', 'STORE', 'BAKERY'],
            'id': ['RUMAH MAKAN', 'WARUNG', 'KEDAI', 'TOKO', 'KAFETARIA']
        }

        self.total_keywords = {
            'en': ['TOTAL', 'SUBTOTAL', 'SUM', 'AMOUNT'],
            'id': ['TOTAL', 'JUMLAH', 'SUBTOTAL']
        }

        self.tax_keywords = {
            'en': ['TAX', 'VAT', 'SERVICE', 'CHARGE'],
            'id': ['PAJAK', 'PPN', 'LAYANAN', 'SERVICE']
        }

    def preprocess_image(self, image_path: str) -> np.ndarray:
        """
        Preprocessing gambar untuk hasil OCR yang lebih baik
        """
        # Read image
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Cannot read image: {image_path}")

        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Apply contrast enhancement
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )

        # Denoising
        denoised = cv2.fastNlMeansDenoising(thresh, None, 10, 7, 21)

        # Morphological operations to remove noise
        kernel = np.ones((2, 2), np.uint8)
        cleaned = cv2.morphologyEx(denoised, cv2.MORPH_CLOSE, kernel)

        return cleaned

    def extract_text(self, image_path: str, languages: List[str] = ['eng', 'ind']) -> str:
        """
        Ekstrak teks dari gambar menggunakan OCR
        """
        try:
            # Preprocess image
            processed_img = self.preprocess_image(image_path)

            # Configure languages
            lang_string = '+'.join(languages)

            # Extract text
            text = pytesseract.image_to_string(
                processed_img,
                lang=lang_string,
                config=self.custom_config
            )

            return text.strip()

        except Exception as e:
            raise Exception(f"OCR extraction failed: {str(e)}")

    def extract_merchant_name(self, text: str) -> str:
        """
        Ekstrak nama merchant/cafe/restoran dari teks OCR
        """
        lines = [line.strip() for line in text.split('\n') if line.strip()]

        # Pattern untuk nama merchant
        merchant_patterns = [
            r'^([A-Z][A-Z\s&\-\.,\'"]+)$',  # All caps dengan simbol
            r'^([A-Za-z][A-Za-z\s&\-\.,\'"]+?)\s+(RESTAURANT|CAFE|COFFEE|SHOP|STORE|BAKERY|WARUNG|RUMAH MAKAN|KEDAI)',  # Name + type
            r'^(PT\s+[^0-9\n]+)',  # PT company names
            r'^(CV\s+[^0-9\n]+)',  # CV company names
        ]

        # Check first 10 lines for merchant name
        for i, line in enumerate(lines[:10]):
            if len(line) < 3 or len(line) > 60:
                continue

            # Skip lines with too many numbers (likely prices)
            if sum(c.isdigit() for c in line) > 4:
                continue

            for pattern in merchant_patterns:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    merchant_name = match.group(1).strip()
                    # Clean up the name
                    merchant_name = re.sub(r'\s+', ' ', merchant_name)
                    merchant_name = re.sub(r'[^\w\s&\-\.,\'"]', '', merchant_name)
                    return merchant_name

        # Fallback: cari line pertama yang substantial
        for line in lines[:5]:
            if (len(line) > 5 and
                len(line) < 40 and
                not line.replace('.', '').replace(',', '').isdigit()):
                return line

        return "Unknown Merchant"

    def extract_date_time(self, text: str) -> Dict[str, Optional[str]]:
        """
        Ekstrak tanggal dan waktu dari teks OCR
        """
        # Date patterns
        date_patterns = [
            # DD-MM-YYYY or DD/MM/YYYY
            r'\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b',
            # YYYY-MM-DD
            r'\b(\d{4}[-/]\d{1,2}[-/]\d{1,2})\b',
            # DD Month YYYY (English)
            r'\b(\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})\b',
            # DD Month YYYY (Indonesian)
            r'\b(\d{1,2}\s+(Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember)\s+\d{2,4})\b',
            # Month DD, YYYY
            r'\b((Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{2,4})\b',
        ]

        # Time patterns
        time_patterns = [
            # 12-hour format with AM/PM
            r'\b(\d{1,2}:\d{2}\s*(AM|PM|am|pm))\b',
            # 24-hour format
            r'\b(\d{1,2}:\d{2})\b',
            # With seconds
            r'\b(\d{1,2}:\d{2}:\d{2})\b',
        ]

        date_found = None
        time_found = None

        # Extract date
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                date_found = matches[0] if isinstance(matches[0], str) else matches[0][0]
                break

        # Extract time
        for pattern in time_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                time_found = matches[0] if isinstance(matches[0], str) else matches[0][0]
                break

        return {
            'date': date_found,
            'time': time_found
        }

    def extract_items(self, text: str) -> List[Dict]:
        """
        Ekstrak item-item pembelian dengan jumlah dan harga
        """
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        items = []

        # Pattern untuk item lines
        item_patterns = [
            # Description quantity price (e.g., "Nasi Goreng 2 25000")
            r'^(.+?)\s+(\d{1,3})\s+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)$',
            # Description price (e.g., "Nasi Goreng 25000")
            r'^(.+?)\s+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)$',
            # Quantity x Description price (e.g., "2x Nasi Goreng 25000")
            r'^(\d+[xX*]\s*.+?)\s+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)$',
            # Description @unit_price quantity (e.g., "Nasi Goreng @12500 2")
            r'^(.+?)\s*@\s*(\d+(?:[.,]\d+)?)\s+(\d+)$',
        ]

        # Keywords to skip (usually totals)
        skip_keywords = [
            'total', 'subtotal', 'tax', 'pajak', 'service', 'charge', 'vat', 'ppn',
            'cash', 'change', 'tunai', 'kembali', 'discount', 'diskon'
        ]

        for line in lines:
            if len(line) < 5:
                continue

            # Skip lines with total keywords
            if any(keyword in line.lower() for keyword in skip_keywords):
                continue

            for pattern in item_patterns:
                match = re.match(pattern, line)
                if match:
                    groups = match.groups()

                    try:
                        if len(groups) == 3:
                            # Description, quantity, price
                            if '@' in line:
                                # Description @unit_price quantity format
                                description = groups[0].strip()
                                unit_price = float(groups[1].replace(',', '.'))
                                quantity = int(groups[2])
                                price = unit_price * quantity
                            else:
                                # Description quantity price format
                                description = groups[0].strip()
                                quantity = int(groups[1])
                                price = float(groups[2].replace(',', '.'))
                        elif len(groups) == 2:
                            # Description price or Quantity x Description price
                            if re.match(r'^\d+[xX*]', groups[0]):
                                # Quantity x Description format
                                qty_match = re.match(r'^(\d+)[xX*]\s*(.+)', groups[0])
                                if qty_match:
                                    quantity = int(qty_match.group(1))
                                    description = qty_match.group(2).strip()
                                else:
                                    quantity = 1
                                    description = groups[0].strip()
                                price = float(groups[1].replace(',', '.'))
                            else:
                                # Description price (assume quantity = 1)
                                description = groups[0].strip()
                                quantity = 1
                                price = float(groups[1].replace(',', '.'))
                        else:
                            continue

                        # Clean up description
                        description = re.sub(r'\s+', ' ', description)
                        description = re.sub(r'[^\w\s]', '', description)

                        # Add item if valid
                        if price > 0 and len(description) > 1:
                            items.append({
                                'description': description,
                                'quantity': quantity,
                                'unit_price': price / quantity if quantity > 0 else price,
                                'total_price': price
                            })
                        break

                    except (ValueError, ZeroDivisionError):
                        continue

        return items

    def extract_totals_and_tax(self, text: str) -> Dict:
        """
        Ekstrak total, service charge, dan pajak
        """
        result = {
            'subtotal': 0.0,
            'service_charge': 0.0,
            'tax': 0.0,
            'tax_percentage': 0,
            'total': 0.0
        }

        # Patterns untuk monetary values
        patterns = {
            'subtotal': [
                r'SUB\s*TOTAL[:\s]+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)',
                r'SUBTOTAL[:\s]+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)',
                r'TOTAL[:\s]+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)',
                r'JUMLAH[:\s]+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)',
            ],
            'service_charge': [
                r'SERVICE\s*CHARGE[:\s]+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)',
                r'SERVICE[:\s]+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)',
                r'LAYANAN[:\s]+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)',
            ],
            'tax': [
                r'TAX[:\s]+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)',
                r'PAJAK[:\s]+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)',
                r'VAT[:\s]+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)',
                r'PPN[:\s]+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)',
            ]
        }

        # Tax percentage patterns
        tax_percentage_patterns = [
            r'TAX\s*[:\s]*(\d+)%',
            r'PAJAK\s*[:\s]*(\d+)%',
            r'VAT\s*[:\s]*(\d+)%',
            r'PPN\s*[:\s]*(\d+)%',
            r'(\d+)%\s*PAJAK',
            r'(\d+)%\s*TAX',
        ]

        # Extract tax percentage
        for pattern in tax_percentage_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                try:
                    result['tax_percentage'] = int(matches[-1])
                    break
                except ValueError:
                    continue

        # Extract monetary values
        for key, pattern_list in patterns.items():
            max_value = 0
            for pattern in pattern_list:
                matches = re.findall(pattern, text, re.IGNORECASE)
                for match in matches:
                    try:
                        # Clean the monetary value
                        value_str = match.replace(',', '')
                        value = float(value_str)
                        max_value = max(max_value, value)
                    except ValueError:
                        continue
            result[key] = max_value

        # Calculate total if not found explicitly
        if result['total'] == 0:
            # Try to find the largest monetary value (usually the total)
            all_money_values = re.findall(r'\b\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?\b', text)
            if all_money_values:
                try:
                    values = [float(v.replace(',', '')) for v in all_money_values]
                    result['total'] = max(values)
                except ValueError:
                    pass

        # Auto-detect tax if percentage is 0 but tax amount is found
        if result['tax_percentage'] == 0 and result['tax'] > 0 and result['subtotal'] > 0:
            calculated_percentage = (result['tax'] / result['subtotal']) * 100
            # Round to nearest common tax percentage
            common_percentages = [10, 11, 12]
            result['tax_percentage'] = min(common_percentages,
                                         key=lambda x: abs(x - calculated_percentage))

        return result

    def process_receipt(self, image_path: str, languages: List[str] = ['eng', 'ind']) -> Dict:
        """
        Proses struk pembayaran dan ekstrak semua informasi
        """
        try:
            # Extract text
            text = self.extract_text(image_path, languages)

            # Extract all information
            result = {
                'merchant': self.extract_merchant_name(text),
                'date_time': self.extract_date_time(text),
                'items': self.extract_items(text),
                'totals': self.extract_totals_and_tax(text),
                'raw_text': text
            }

            return result

        except Exception as e:
            raise Exception(f"Receipt processing failed: {str(e)}")