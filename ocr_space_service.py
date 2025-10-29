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
            'currency': 'IDR',
            'processing_method': 'OCR Space API'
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
        """Parse Indonesian Rupiah text to float with comprehensive handling"""
        # Remove currency symbols and whitespace
        cleaned = re.sub(r'[^\d,.]', '', text)

        if not cleaned:
            return 0.0

        # Handle special cases:
        # 1. If exactly 3 digits after comma and no dots, treat comma as thousand separator
        #    Format like "300,500" should become 300500, not 300.500
        # 2. If format is "1.000,000" (millions), treat dots as thousand separators and comma as thousands
        # 3. Handle "1.000.000" format (dots as thousands only)
        # 4. Normal case: remove dots and treat comma as decimal

        # Case 1: 3 digits after comma, no dots (e.g., "300,500")
        comma_match = re.match(r'^(\d+),(\d{3})$', cleaned)
        if comma_match:
            # Treat comma as thousand separator
            normalized = comma_match.group(1) + comma_match.group(2)
            return float(normalized)

        # Case 1.5: Format like "1,000,000" (commas as thousand separators throughout)
        commas_match = re.match(r'^(\d+),(\d{3}),(\d{3})$', cleaned)
        if commas_match:
            # "1,000,000" -> "1000000"
            normalized = commas_match.group(1) + commas_match.group(2) + commas_match.group(3)
            return float(normalized)

        # Case 2: Format like "1.000,000" or "1.000.000" (millions with dots)
        if '.' in cleaned:
            # Check if it's "1.000,000" format (dots and comma)
            mixed_match = re.match(r'^(\d+)\.(\d{3}),(\d{3})$', cleaned)
            if mixed_match:
                # "1.000,000" -> "1000000"
                normalized = mixed_match.group(1) + mixed_match.group(2) + mixed_match.group(3)
                return float(normalized)

            # Check if it's "1.000.000" format (dots only)
            dots_only_match = re.match(r'^(\d+)\.(\d{3})\.(\d{3})$', cleaned)
            if dots_only_match:
                # "1.000.000" -> "1000000"
                normalized = dots_only_match.group(1) + dots_only_match.group(2) + dots_only_match.group(3)
                return float(normalized)

            # Check if it's "10.000" format (one dot, thousands)
            one_dot_match = re.match(r'^(\d+)\.(\d{3})$', cleaned)
            if one_dot_match:
                # "10.000" -> "10000"
                normalized = one_dot_match.group(1) + one_dot_match.group(2)
                return float(normalized)

        # Case 3: Format like "1000000" (no separators, but large number)
        if re.match(r'^\d{7,}$', cleaned):  # 7+ digits, likely millions
            return float(cleaned)

        # Normal case: remove dots and treat comma as decimal separator
        normalized = cleaned.replace('.', '').replace(',', '.')

        try:
            return float(normalized)
        except ValueError:
            return 0.0

    def _determine_unit_price(self, detected_amount: int, quantity: int, description: str) -> int:
        """
        Intelligent determination of unit price vs total price using multiple heuristics

        Args:
            detected_amount: Amount detected by OCR
            quantity: Quantity of items
            description: Item description for context

        Returns:
            Unit price per item
        """
        # Heuristic 1: Perfect divisibility check
        if detected_amount % quantity == 0:
            potential_unit_price = detected_amount // quantity

            # Only consider it's total price if multiple heuristics agree
            total_price_indicators = 0

            # Heuristic 2: Check if unit price makes sense (typical price ranges)
            if 1000 <= potential_unit_price <= 100000:  # Reasonable unit price range
                total_price_indicators += 1

            # Heuristic 3: Check if detected amount is unusually high for single item
            if detected_amount > 50000 and quantity > 1:  # High amounts with multiple items likely total
                total_price_indicators += 1

            # Heuristic 4: Check if description suggests it's typically cheaper per item
            cheap_items = ['teh', 'kopi', 'es', 'air', 'sambal', 'kerupuk', 'tissue', 'bumbu']
            if any(item in description.lower() for item in cheap_items):
                if potential_unit_price < 10000:  # Cheap items with reasonable unit price
                    total_price_indicators += 2  # Strong indicator for cheap items

            # Heuristic 5: Round number check (but not too strict)
            if detected_amount % 1000 == 0 and quantity > 1:
                total_price_indicators += 1

            # Heuristic 6: Price ratio analysis for common scenarios (reduced weight)
            if quantity == 2 and 20000 <= detected_amount <= 100000:  # Common 2-item total range
                total_price_indicators += 0.5
            elif quantity >= 3 and 30000 <= detected_amount <= 150000:  # Common multi-item total range
                total_price_indicators += 0.5

            # Heuristic 7: Item-specific price range validation
            # Some items have typical price ranges
            expensive_items = ['rendang', 'steak', 'seafood', 'lobster', 'salmon', 'special', 't-bone', 'tbone']
            medium_items = ['ayam', 'sapi', 'ikan', 'nasi', 'mie', 'soto', 'bakmi', 'bubur', 'ice tea', 'tea']
            cheap_items = ['teh', 'kopi', 'es', 'air', 'sambal', 'kerupuk', 'tissue', 'bumbu', 'nasi putih']

            desc_lower = description.lower()
            if any(item in desc_lower for item in expensive_items):
                # Very expensive items like T-bone 500gr, if divided price is too cheap, it's likely total
                if potential_unit_price <= 500000:  # Less than or equal to 500K is cheap for T-bone
                    total_price_indicators += 1  # Strong indicator it's total price
            elif any(item in desc_lower for item in medium_items):
                # Medium items like Ice tea - check if potential unit price is reasonable
                # If it's in reasonable range (8K-100K), don't penalize
                if potential_unit_price < 8000:  # Too cheap for medium items
                    total_price_indicators -= 1  # Penalty
            elif any(item in desc_lower for item in cheap_items):
                if potential_unit_price > 15000:  # Too expensive for cheap items
                    total_price_indicators -= 1  # Penalty

            # Heuristic 8: High amount with reasonable division
            # If detected amount is very high and division results in reasonable unit price
            if detected_amount >= 500000:  # Half million or more
                if 50000 <= potential_unit_price <= 500000:  # Reasonable unit price range for expensive items
                    total_price_indicators += 1  # Strong indicator it's total price

            # Decision: Need at least 4 strong indicators to consider it total price
            # Very conservative to avoid false positives
            if total_price_indicators >= 4 and potential_unit_price >= 1000:
                return potential_unit_price

        # If not divisible or not enough indicators, treat as unit price
        return detected_amount

    def _extract_items(self, text: str) -> List[Dict[str, Any]]:
        """Extract items with quantities and prices"""
        lines = text.split('\n')
        items = []

        # Simple patterns for item lines based on exact OCR format
        item_patterns = [
            # Main pattern: "2x T-Bone 500gr	1,000,000"
            r'^(\d+)[xX*]\s+(.+?)\t+([\d,\.]+)\t*$',  # Qty x Description[TAB]Price

            # Alternative patterns
            r'^(\d+)[xX*]\s+(.+?)\s+([\d,\.]+)$',  # Qty x Description Price
            r'^(\d+)[xX*]\s+([A-Za-z\s\-\.\d]+?)\t+([\d,\.]+)\t*$',  # Qty x Description[TAB]Price

            # Description only with price (quantity = 1)
            r'^([A-Za-z\s\-\.\d]+?)\t+([\d,\.]+)\t*$',  # Description[TAB]Price
            r'^([A-Za-z\s\-\.\d]+?)\s+([\d,\.]+)$',  # Description Price
        ]

        # Skip keywords - Simple and focused
        skip_keywords = [
            'total', 'subtotal', 'tax', 'pajak', 'service', 'charge', 'vat', 'ppn',
            'cash', 'change', 'discount', 'payment', 'thank you', 'terima kasih',
            'nama', 'meja', 'no', 'tanggal', 'waktu', 'kasir', 'alamat'
        ]

        # Process each line
        for line in lines:
            line = line.strip()
            if len(line) < 5:
                continue

            # Skip if contains skip keywords
            if any(keyword in line.lower() for keyword in skip_keywords):
                continue

            # Try each pattern
            for pattern in item_patterns:
                match = re.match(pattern, line)
                if match:
                    groups = match.groups()

                    if len(groups) == 3:
                        # Pattern: Qty x Description[TAB]TotalPrice
                        quantity = int(groups[0])
                        description = groups[1].strip()
                        total_price_text = groups[2].strip()
                        total_price = self._parse_rupiah(total_price_text)

                        # Calculate unit price from total price
                        unit_price = total_price // quantity if quantity > 0 else total_price

                    elif len(groups) == 2:
                        # Pattern: Description[TAB]Price (quantity = 1)
                        if re.match(r'^\d+[xX*]', groups[0].strip()):
                            # Quantity x Description, price
                            qty_match = re.match(r'^(\d+)[xX*]\s*(.+)', groups[0].strip())
                            if qty_match:
                                quantity = int(qty_match.group(1))
                                description = qty_match.group(2).strip()
                                price_text = groups[1].strip()
                            else:
                                description = groups[0].strip()
                                quantity = 1
                                price_text = groups[1].strip()
                        else:
                            # Description, price (quantity = 1)
                            description = groups[0].strip()
                            quantity = 1
                            price_text = groups[1].strip()

                        # Parse as total price and calculate unit price
                        total_price = self._parse_rupiah(price_text)
                        unit_price = total_price // quantity if quantity > 0 else total_price
                    else:
                        continue

                    # Only add valid items with reasonable prices
                    if unit_price > 100 and len(description) > 2:
                        items.append({
                            'description': description,
                            'quantity': quantity,
                            'price': unit_price,
                            'total': quantity * unit_price
                        })
                    break  # Found a match, move to next line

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
                # Indonesian format with commas as thousand separators (most important first!)
                r'Subtotal[:\s]+(\d{1,3},\d{3},\d{3})',  # "2,845,000"
                r'Subtotal[:\s]+(\d{1,3},\d{3})',        # "150,000"
                # Indonesian format with Rp - Enhanced for 3-digit comma
                r'SUB\s*TOTAL[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'SUBTOTAL[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Subtotal[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                # Standard formats with enhanced patterns
                r'SUB\s*TOTAL[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'SUBTOTAL[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Subtotal[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Subtotal[:\s]+(\d+)',
            ],
            'service_charge': [
                # Indonesian format with commas as thousand separators (most important first!)
                r'Service Charge[:\s]+(\d{1,3},\d{3},\d{3})',  # "Service Charge 284,500"
                r'Service Charge[:\s]+(\d{1,3},\d{3})',        # "Service Charge 150,000"
                r'SERVICE\s*CHARGE[:\s]+(\d{1,3},\d{3},\d{3})',
                r'SERVICE\s*CHARGE[:\s]+(\d{1,3},\d{3})',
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
                # Indonesian format with commas as thousand separators (most important first!)
                r'Tax\s+(\d+)%\s+([\d]{1,3},\d{3},\d{3})',  # "Tax 11% 312,950"
                r'Tax\s+(\d+)%\s+([\d]{1,3},\d{3})',        # "Tax 11% 150,000"
                r'PAJAK\s+(\d+)%\s+([\d]{1,3},\d{3},\d{3})',
                r'PAJAK\s+(\d+)%\s+([\d]{1,3},\d{3})',
                r'VAT\s+(\d+)%\s+([\d]{1,3},\d{3},\d{3})',
                r'VAT\s+(\d+)%\s+([\d]{1,3},\d{3})',
                r'PPN\s+(\d+)%\s+([\d]{1,3},\d{3},\d{3})',
                r'PPN\s+(\d+)%\s+([\d]{1,3},\d{3})',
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
                # Indonesian format with commas as thousand separators (most important first!)
                r'Total[:\s]+(\d{1,3},\d{3},\d{3})',  # "3,157,950"
                r'Total[:\s]+(\d{1,3},\d{3})',        # "150,000"
                # Indonesian format with Rp - Enhanced for 3-digit comma
                r'TOTAL[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'GRAND\s*TOTAL[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Total[:\s]*Rp\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                # Standard formats with enhanced patterns
                r'TOTAL[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'GRAND\s*TOTAL[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
                r'Total[:\s]+([\d]{1,3}(?:\.\d{3})*(?:,\d{3})?)',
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

        # Calculate tax if not found but percentage is available
        if result['tax'] == 0 and result['tax_percentage'] > 0 and result['subtotal'] > 0:
            # Calculate tax based on percentage: Tax = Subtotal × tax_percentage
            result['tax'] = result['subtotal'] * (result['tax_percentage'] / 100)
            print(f"[INFO] Calculated tax from percentage: {result['tax_percentage']}% of {result['subtotal']} = {result['tax']}")

        # Calculate total using correct formula: Total = Subtotal + Tax + Service Charge
        if result['total'] == 0:
            result['total'] = result['subtotal'] + result['service_charge'] + result['tax']
            print(f"[INFO] Calculated total: {result['subtotal']} + {result['service_charge']} + {result['tax']} = {result['total']}")
        else:
            # If total is found in OCR, verify it matches our calculation
            expected_total = result['subtotal'] + result['service_charge'] + result['tax']
            if abs(result['total'] - expected_total) > 100:  # Allow small difference for rounding
                print(f"[WARNING] OCR total ({result['total']}) differs from calculated total ({expected_total})")
                # Use calculated total for consistency
                result['total'] = expected_total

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