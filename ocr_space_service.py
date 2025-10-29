import requests
import os
import json
import base64
from PIL import Image
import io
import re
from typing import Dict, List, Optional, Any

class OCRSpaceService:
    """OCR Service using OCR Space API"""

    def __init__(self, api_key: str = None, api_url: str = None):
        self.api_key = api_key or os.environ.get('OCR_SPACE_API_KEY')
        self.api_url = api_url or os.environ.get('OCR_SPACE_API_URL', 'https://api.ocr.space/parse/image')

    def process_image(self, image_path: str, languages: List[str] = ['eng']) -> Dict[str, Any]:
        """
        Process image using OCR Space API

        Args:
            image_path: Path to image file
            languages: List of language codes (e.g., ['eng', 'ind'])

        Returns:
            Dictionary containing OCR results
        """
        try:
            # Prepare language parameter - OCR Space uses 'eng' for multiple languages
            if len(languages) > 1:
                language = 'eng'  # Use English for multi-language support
            else:
                language = languages[0]

            # Read and encode image
            with open(image_path, 'rb') as image_file:
                image_data = image_file.read()
                base64_image = base64.b64encode(image_data).decode('utf-8')

            # Prepare API request with correct parameters
            payload = {
                'apikey': self.api_key,
                'language': language,
                'isOverlayRequired': False,
                'detectOrientation': True,
                'scale': True,
                'OCREngine': 2,
                'isTable': True,
                'base64Image': f'data:image/png;base64,{base64_image}'
            }

            # Make API request
            response = requests.post(self.api_url, data=payload)
            response.raise_for_status()

            result = response.json()

            if result.get('IsErroredOnProcessing', False):
                raise Exception(f"OCR Space API Error: {result.get('ErrorMessage', 'Unknown error')}")

            # Extract and return parsed results
            parsed_results = result.get('ParsedResults', [])
            if not parsed_results:
                return {
                    'raw_text': '',
                    'confidence': 0,
                    'success': False,
                    'error': 'No text found in image'
                }

            # Get first result
            first_result = parsed_results[0]
            raw_text = first_result.get('ParsedText', '')

            return {
                'raw_text': raw_text,
                'confidence': first_result.get('TextOverlay', {}).get('Lines', []),
                'success': True,
                'error': None,
                'file_name': os.path.basename(image_path)
            }

        except requests.exceptions.RequestException as e:
            return {
                'raw_text': '',
                'confidence': 0,
                'success': False,
                'error': f'API request failed: {str(e)}'
            }
        except Exception as e:
            return {
                'raw_text': '',
                'confidence': 0,
                'success': False,
                'error': f'Processing failed: {str(e)}'
            }

    def process_receipt(self, image_path: str, languages: List[str] = ['eng', 'ind']) -> Dict[str, Any]:
        """
        Process receipt image and extract structured information

        Args:
            image_path: Path to receipt image
            languages: List of language codes

        Returns:
            Dictionary containing structured receipt data
        """
        # Get raw OCR text
        ocr_result = self.process_image(image_path, languages)

        if not ocr_result['success']:
            return {
                'success': False,
                'error': ocr_result['error'],
                'raw_text': ''
            }

        raw_text = ocr_result['raw_text']

        # Extract structured information
        merchant = self._extract_merchant_name(raw_text)
        date_time = self._extract_date_time(raw_text)
        items = self._extract_items(raw_text)
        totals = self._extract_totals_and_tax(raw_text)

        # Calculate suggested split
        total_amount = totals.get('total', 0)
        suggested_split = max(1, len(items)) if items else 1

        return {
            'success': True,
            'merchant': merchant,
            'date_time': date_time,
            'items': items,
            'totals': totals,
            'suggested_split': suggested_split,
            'raw_text': raw_text,
            'confidence': self._calculate_confidence(ocr_result.get('confidence', [])),
            'currency': 'IDR'
        }

    def _extract_merchant_name(self, text: str) -> str:
        """Extract merchant/restaurant name from OCR text"""
        lines = text.split('\n')

        # Common patterns for merchant names
        merchant_patterns = [
            r'^([A-Z][A-Z\s&\-\.,\'"]+)$',  # All caps
            r'^([A-Za-z][A-Za-z\s&\-\.,\'"]+?)\s+(RESTAURANT|CAFE|COFFEE|SHOP|STORE|BAKERY|WARUNG|RUMAH MAKAN|KEDAI)',
            r'^(PT\s+[^0-9\n]+)',  # PT company names
            r'^(CV\s+[^0-9\n]+)',  # CV company names
        ]

        for i, line in enumerate(lines[:10]):  # Check first 10 lines
            line = line.strip()
            if len(line) > 3 and len(line) < 50:
                for pattern in merchant_patterns:
                    match = re.match(pattern, line)
                    if match:
                        return match.group(1).strip()

        # If no pattern matches, try first substantial line
        for line in lines[:5]:
            line = line.strip()
            if len(line) > 5 and not any(char.isdigit() for char in line):
                return line

        return "Unknown Merchant"

    def _extract_date_time(self, text: str) -> Dict[str, Optional[str]]:
        """Extract date and time from OCR text"""
        # Date patterns
        date_patterns = [
            r'\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b',
            r'\b(\d{4}[-/]\d{1,2}[-/]\d{1,2})\b',
            r'\b(\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})\b',
            r'\b(\d{1,2}\s+(Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember)\s+\d{2,4})\b',
            r'\b((Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{2,4})\b',
        ]

        # Time patterns
        time_patterns = [
            r'\b(\d{1,2}:\d{2}\s*(AM|PM|am|pm))\b',
            r'\b(\d{1,2}:\d{2})\b',
            r'\b(\d{1,2}:\d{2}:\d{2})\b',
        ]

        date_found = None
        time_found = None

        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                date_found = match.group(1)
                break

        for pattern in time_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                time_found = match.group(1)
                break

        return {
            'date': date_found,
            'time': time_found
        }

    def _parse_rupiah(self, text: str) -> float:
        """Parse Indonesian Rupiah text to float with enhanced handling"""
        # Remove currency symbols and whitespace
        cleaned = re.sub(r'[^\d,.]', '', text)

        # Handle special cases:
        # 1. If exactly 3 digits after comma and no dots, treat comma as thousand separator
        #    Format like "300,500" should become 300500, not 300.500
        # 2. If format is "1.000,000" (millions), treat dots as thousand separators and comma as thousands
        # 3. Normal case: remove dots and treat comma as decimal

        # Case 1: 3 digits after comma, no dots (e.g., "300,500")
        comma_match = re.match(r'^(\d+),(\d{3})$', cleaned)
        if comma_match:
            # Treat comma as thousand separator
            normalized = comma_match.group(1) + comma_match.group(2)
            return float(normalized)

        # Case 2: Format like "1.000,000" (millions with dots and comma)
        if '.' in cleaned and ',' in cleaned:
            # Check if it's millions format (dots as thousands, comma as thousands)
            millions_match = re.match(r'^(\d+)\.(\d{3}),(\d{3})$', cleaned)
            if millions_match:
                # "1.000,000" -> "1000000"
                normalized = millions_match.group(1) + millions_match.group(2) + millions_match.group(3)
                return float(normalized)

        # Normal case: remove dots (thousand separators) and replace comma with dot (decimal separator)
        normalized = cleaned.replace('.', '').replace(',', '.')

        try:
            return float(normalized)
        except ValueError:
            return 0.0

    def _extract_items(self, text: str) -> List[Dict[str, Any]]:
        """Extract items with quantities and prices"""
        lines = text.split('\n')
        items = []

        # Enhanced pattern for item lines (description, quantity, price) - Indonesia friendly
        item_patterns = [
            # Multi-line patterns: Handle description on one line, quantity and price on next line
            # These will be handled with multi-line processing

            # Indonesia format with Rp prefix - More specific patterns
            r'^(.+?)\s+Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)$',  # Description Rp 1.234,567 format
            r'^(.+?)\s+Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{1,2})?)$',  # Description Rp 1.234,56 format
            r'^(.+?)\s+Rp\s*([\d]+,\d{3})$',  # Description Rp 123,456 format (3 digits after comma)
            r'^(\d+[xX*]\s*.+?)\s+Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)$',  # Quantity x Description Rp price
            r'^(.+?)\s+(\d+)\s+Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)$',  # Description quantity Rp price

            # Standard formats with better comma handling
            r'^(.+?)\s+(\d+)\s+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)$',  # Description quantity price with 3 digits after comma
            r'^(.+?)\s+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)$',  # Description price with thousands separator
            r'^(.+?)\s+([\d]+,\d{3})$',  # Description price like 300,500
            r'^(.+?)\s+([\d]+\.\d{3})$',  # Description price like 300.500 (if dot used as thousands)
            r'^(\d+[xX*]\s*.+?)\s+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)$',  # Quantity x Description price
            r'^([A-Za-z\s\u00C0-\u017F]+?)\s+(\d+)\s+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)$',  # Description quantity price with unicode

            # Indonesian receipt formats - Enhanced
            r'^([A-Za-z\s\u00C0-\u017F\-]+?)\s+(\d{1,3}(?:\.\d{3})*(?:,\d{3})?)$',  # Description with thousands separator
            r'^(\d+)\s+([A-Za-z\s\u00C0-\u017F\-]+?)\s+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)$',  # Qty Description price

            # Special patterns for 3-digit after comma
            r'^(.+?)\s+(\d{1,3},\d{3})$',  # Simple Description 123,456
            r'^(\d+[xX*]\s*.+?)\s+(\d{1,3},\d{3})$',  # Quantity x Description 123,456
        ]

        # Skip keywords - Enhanced for Indonesian receipts
        skip_keywords = [
            # English keywords
            'total', 'subtotal', 'tax', 'service', 'charge', 'vat', 'ppn',
            'cash', 'change', 'discount', 'payment', 'thank you', 'receipt',
            # Indonesian keywords
            'total', 'subtotal', 'pajak', 'layanan', 'biaya', 'ppn', 'vat',
            'tunai', 'kembali', 'diskon', 'pembayaran', 'terima kasih', 'struk',
            # Common receipt terms
            'nama', 'meja', 'no', 'nomor', 'kasir', 'alamat', 'tanggal', 'waktu',
            'qty', 'quantity', 'amount', 'harga', 'harga total', 'subtotal',
            # Store/restaurant info
            'warung', 'resto', 'restaurant', 'cafe', 'coffee', 'shop', 'store',
            # Payment methods
            'debit', 'credit', 'kartu', 'debit card', 'credit card', 'emoney', 'ewallet',
            # Footer text
            'thank you', 'terima kasih', 'dibayar', 'paid', 'change'
        ]

        # First pass: Try single-line patterns
        for line in lines:
            line = line.strip()
            if len(line) < 5:
                continue

            # Skip if contains skip keywords
            if any(keyword in line.lower() for keyword in skip_keywords):
                continue

            for pattern in item_patterns:
                match = re.match(pattern, line)
                if match:
                    groups = match.groups()

                    if len(groups) == 3:
                        # Description, quantity, price OR Description, price, extra group
                        description = groups[0].strip()

                        # Check if this is Description quantity Rp price pattern
                        if 'Rp' in line and groups[1].isdigit():
                            quantity = int(groups[1])
                            price = self._parse_rupiah(groups[2])
                        else:
                            # Check if first group is quantity
                            if groups[0].strip().isdigit() or re.match(r'^\d+[xX*]', groups[0].strip()):
                                quantity = int(re.match(r'^(\d+)', groups[0].strip()).group(1)) if re.match(r'^\d+', groups[0].strip()) else 1
                                description = groups[1].strip()
                                price = self._parse_rupiah(groups[2])
                            else:
                                quantity = int(groups[1]) if groups[1].isdigit() else 1
                                price = self._parse_rupiah(groups[2])

                    elif len(groups) == 2:
                        # Description, price (quantity assumed as 1) OR Quantity x Description, price
                        if re.match(r'^\d+[xX*]', groups[0].strip()):
                            # Quantity x Description, price
                            qty_match = re.match(r'^(\d+)[xX*]\s*(.+)', groups[0].strip())
                            if qty_match:
                                quantity = int(qty_match.group(1))
                                description = qty_match.group(2).strip()
                                price = self._parse_rupiah(groups[1])
                            else:
                                description = groups[0].strip()
                                quantity = 1
                                price = self._parse_rupiah(groups[1])
                        else:
                            # Description, price
                            description = groups[0].strip()
                            quantity = 1
                            price = self._parse_rupiah(groups[1])
                    else:
                        continue

                    # Only add valid items with reasonable prices
                    if price > 100 and len(description) > 2:
                        items.append({
                            'description': description,
                            'quantity': quantity,
                            'price': price,
                            'total': quantity * price
                        })
                        break

        # Second pass: Multi-line processing for description + quantity/price on separate lines
        i = 0
        while i < len(lines) - 1:
            current_line = lines[i].strip()
            next_line = lines[i + 1].strip()

            # Skip short lines or lines with skip keywords
            if (len(current_line) < 3 or
                len(next_line) < 3 or
                any(keyword in current_line.lower() for keyword in skip_keywords) or
                any(keyword in next_line.lower() for keyword in skip_keywords)):
                i += 1
                continue

            # Pattern: Description line followed by quantity and price line
            # Example: "Nasi Goreng Special" followed by "      2   300,500"
            price_qty_match = re.match(r'^\s*(\d+)\s+([\d,\.]+)\s*$', next_line)
            if price_qty_match:
                quantity = int(price_qty_match.group(1))
                price_text = price_qty_match.group(2)
                price = self._parse_rupiah(price_text)

                if price > 100 and len(current_line) > 2:
                    items.append({
                        'description': current_line,
                        'quantity': quantity,
                        'price': price,
                        'total': quantity * price
                    })
                    i += 2  # Skip both lines
                    continue

            # Pattern: Description line followed by price only line
            # Example: "Nasi Goreng" followed by "300,500"
            price_match = re.match(r'^\s*([\d,\.]+)\s*$', next_line)
            if price_match and not re.match(r'^\d+\s+', next_line):  # Make sure it's not a quantity
                price_text = price_match.group(1)
                price = self._parse_rupiah(price_text)

                if price > 100 and len(current_line) > 2:
                    items.append({
                        'description': current_line,
                        'quantity': 1,
                        'price': price,
                        'total': price
                    })
                    i += 2  # Skip both lines
                    continue

            i += 1

        return items

    def _extract_totals_and_tax(self, text: str) -> Dict[str, float]:
        """Extract totals and tax information"""
        lines = text.split('\n')

        # Initialize result
        result = {
            'subtotal': 0,
            'service_charge': 0,
            'tax': 0,
            'tax_percentage': 0,
            'total': 0
        }

        # Patterns for different totals - Enhanced for Indonesian format with 3-digit comma support
        patterns = {
            'subtotal': [
                # Indonesian format with Rp - Enhanced for 3-digit comma
                r'SUB\s*TOTAL[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'SUBTOTAL[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Subtotal[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                # Standard formats with enhanced patterns
                r'SUB\s*TOTAL[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'SUBTOTAL[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Subtotal[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Subtotal[:\s]+(\d{1,3},\d{3})',  # Special for 3-digit comma
                r'Subtotal[:\s]+(\d+)',
            ],
            'service_charge': [
                # Indonesian format with Rp - Enhanced for 3-digit comma
                r'SERVICE\s*CHARGE[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'SERVICE[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Service Charge[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                # Standard formats with enhanced patterns
                r'SERVICE\s*CHARGE[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'SERVICE[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Service Charge[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
            ],
            'tax': [
                # Indonesian format with Rp - Enhanced for 3-digit comma
                r'TAX[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'PAJAK[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'VAT[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'PPN[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                # Percentage format with amount - Enhanced
                r'(?:Tax|PAJAK|VAT|PPN)\s*\((\d+)%\)[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'(?:Tax|PAJAK|VAT|PPN)\s*\((\d+)%\)[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                # Standard formats with enhanced patterns
                r'TAX[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'PAJAK[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'VAT[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'PPN[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Tax\s*\((\d+)%\)[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
            ],
            'total': [
                # Indonesian format with Rp - Enhanced for 3-digit comma
                r'TOTAL[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'GRAND\s*TOTAL[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Total[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                # Standard formats with enhanced patterns
                r'TOTAL[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'GRAND\s*TOTAL[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Total[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Total[:\s]+(\d{1,3},\d{3})',  # Special for 3-digit comma
                r'Total[:\s]+(\d+)',
            ]
        }

        # Tax percentage patterns
        tax_percentage_patterns = [
            r'TAX\s*(\d+)%',
            r'PAJAK\s*(\d+)%',
            r'VAT\s*(\d+)%',
            r'PPN\s*(\d+)%',
        ]

        # Find tax percentage
        for pattern in tax_percentage_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result['tax_percentage'] = int(match.group(1))
                break

        # Extract monetary values
        for key, pattern_list in patterns.items():
            for pattern in pattern_list:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    # Handle patterns with multiple capture groups
                    if len(matches[-1]) > 1 and isinstance(matches[-1], tuple):
                        # For patterns like Tax (10%): Rp 3.000 - take the last group (amount)
                        value = matches[-1][-1]
                        # Also extract percentage if it's a tax pattern
                        if key == 'tax' and len(matches[-1]) > 1:
                            try:
                                result['tax_percentage'] = int(matches[-1][0])
                            except (ValueError, IndexError):
                                pass
                    else:
                        # For single capture group patterns
                        value = matches[-1]

                    # Parse the value using Rupiah parser
                    parsed_value = self._parse_rupiah(value)
                    if parsed_value > 0:
                        result[key] = parsed_value
                        break

        # Calculate total if not explicitly found
        if result['total'] == 0:
            result['total'] = result['subtotal'] + result['service_charge'] + result['tax']

        return result

    def _calculate_confidence(self, confidence_data: List) -> float:
        """Calculate overall confidence score"""
        if not confidence_data:
            return 0.0

        # Simple average of line confidence if available
        try:
            confidences = []
            for line in confidence_data:
                if isinstance(line, dict) and 'Words' in line:
                    for word in line.get('Words', []):
                        if isinstance(word, dict) and 'Confidence' in word:
                            confidences.append(float(word['Confidence']))

            if confidences:
                return sum(confidences) / len(confidences)
        except (ValueError, TypeError):
            pass

        return 75.0  # Default confidence