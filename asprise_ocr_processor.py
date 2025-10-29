import requests
import os
import json
import tempfile
from typing import Dict, List, Optional
from datetime import datetime

class AspriseOCRProcessor:
    """
    Asprise OCR Processor untuk receipt processing menggunakan Asprise API
    """

    def __init__(self):
        # Asprise OCR API Configuration
        self.api_url = "https://ocr.asprise.com/api/v1/receipt"
        self.client_id = os.getenv('ASPRISE_CLIENT_ID', 'TEST')  # Use 'TEST' for testing
        self.recognizer = os.getenv('ASPRISE_RECOGNIZER', 'auto')  # 'US', 'CA', 'JP', 'SG' or 'auto'

        self.timeout = 30  # 30 seconds timeout

        print(f"[INFO] Asprise OCR Processor initialized")
        print(f"[INFO] Client ID: {self.client_id}")
        print(f"[INFO] Recognizer: {self.recognizer}")

    def process_receipt_with_asprise(self, image_path: str) -> Dict:
        """
        Process receipt image menggunakan Asprise OCR API
        """
        try:
            # Prepare data for Asprise API
            data = {
                'client_id': self.client_id,
                'recognizer': self.recognizer,
                'ref_no': f'ocr_splitbill_{datetime.now().strftime("%Y%m%d_%H%M%S")}'
            }

            print(f"[INFO] Sending image to Asprise OCR API: {image_path}")

            # Open and send image
            with open(image_path, 'rb') as image_file:
                files = {"file": image_file}

                response = requests.post(
                    self.api_url,
                    data=data,
                    files=files,
                    timeout=self.timeout
                )

            # Check response
            if response.status_code != 200:
                print(f"[ERROR] Asprise API Error: {response.status_code} - {response.text}")
                return self.get_fallback_result(f"API Error: {response.status_code}")

            # Parse JSON response
            try:
                asprise_data = response.json()
                print(f"[SUCCESS] Asprise OCR response received")
                return self.parse_asprise_response(asprise_data, image_path)

            except json.JSONDecodeError as e:
                print(f"[ERROR] Failed to parse Asprise response: {str(e)}")
                return self.get_fallback_result("JSON Parse Error")

        except requests.exceptions.Timeout:
            print("[ERROR] Asprise API request timeout")
            return self.get_fallback_result("Request Timeout")

        except requests.exceptions.ConnectionError:
            print("[ERROR] Failed to connect to Asprise API")
            return self.get_fallback_result("Connection Error")

        except Exception as e:
            print(f"[ERROR] Unexpected error in Asprise OCR: {str(e)}")
            return self.get_fallback_result(f"Error: {str(e)}")

    def parse_asprise_response(self, asprise_data: Dict, image_path: str) -> Dict:
        """
        Parse Asprise API response dan convert ke format yang kita butuhkan
        """
        try:
            # Debug: Print actual response structure
            print(f"[DEBUG] Asprise response structure: {json.dumps(asprise_data, indent=2)}")

            # Handle actual Asprise response format (based on your test.py result)
            # Format: {receipts: [{merchant_name, items, total, ocr_text, ocr_confidence}]}

            # Check if this is an error response
            if not asprise_data.get('success', True):
                return self.get_fallback_result(f"API Error: {asprise_data.get('message', 'Unknown error')}")

            receipts = asprise_data.get('receipts', [])
            if not receipts:
                return self.get_fallback_result("No receipts found in response")

            # Use first receipt
            receipt = receipts[0]

            # Extract basic information from actual Asprise format
            merchant = receipt.get('merchant_name', 'Unknown Merchant')
            raw_text = receipt.get('ocr_text', '')
            confidence = receipt.get('ocr_confidence', 0)
            currency = receipt.get('currency', 'IDR')

            # Extract items from Asprise items array
            items_data = receipt.get('items', [])
            items = []
            for item in items_data:
                if isinstance(item, dict):
                    # Handle Asprise item structure
                    description = item.get('description', '')
                    qty = int(item.get('qty', 1))
                    amount = float(item.get('amount', 0))

                    if description and amount > 0:
                        items.append({
                            'description': description,
                            'quantity': qty,
                            'price': amount / qty if qty > 0 else amount,  # Calculate unit price
                            'total': amount
                        })

            # Extract totals from receipt
            total = float(receipt.get('total', 0))
            subtotal = float(receipt.get('subtotal', 0))
            tax = 0  # Tax not directly provided in this format
            service_charge = 0

            # Try to extract tax and service charge from raw text
            if raw_text:
                totals_from_text = self.extract_totals_from_text(raw_text)
                if totals_from_text['total'] > 0:
                    # Use text-based totals if receipt totals are null/0
                    total = totals_from_text['total']
                if totals_from_text['tax'] > 0:
                    tax = totals_from_text['tax']
                if totals_from_text['service_charge'] > 0:
                    service_charge = totals_from_text['service_charge']

            # If still no total, calculate from items
            if total == 0 and subtotal == 0:
                subtotal = sum(item['total'] for item in items)
                total = subtotal + tax + service_charge

            # Calculate tax percentage
            tax_percentage = 0
            if subtotal > 0 and tax > 0:
                tax_percentage = round((tax / subtotal) * 100)

            # Calculate suggested split (assuming 2 people by default)
            suggested_split = total / 2 if total > 0 else 0

            # Extract date/time from receipt or raw text
            date = receipt.get('date')
            time = receipt.get('time')
            date_time = {'date': date, 'time': time}

            # If no date/time from receipt, try to extract from text
            if not date or not time:
                text_datetime = self.extract_datetime_from_text(raw_text)
                date_time = text_datetime

            # Build totals object
            totals = {
                'subtotal': subtotal,
                'service_charge': service_charge,
                'tax': tax,
                'tax_percentage': tax_percentage,
                'total': total
            }

            # Build lines array
            lines = [line for line in raw_text.split('\n') if line.strip()] if raw_text else []

            print(f"[INFO] Extracted merchant: {merchant}")
            print(f"[INFO] Items count: {len(items)}")
            print(f"[INFO] Confidence: {confidence}")
            print(f"[INFO] Total: Rp {total:,.0f}")

            return {
                'merchant': merchant,
                'date_time': date_time,
                'items': items,
                'totals': totals,
                'raw_text': raw_text,
                'lines': lines,
                'ocr_method': 'asprise_api',
                'processing_timestamp': datetime.now().isoformat(),
                'source_file': os.path.basename(image_path),
                'suggested_split': suggested_split,
                'currency': currency,
                'success': True,
                'confidence': confidence
            }

        except Exception as e:
            print(f"[ERROR] Failed to parse Asprise response: {str(e)}")
            import traceback
            traceback.print_exc()
            return self.get_fallback_result("Parse Error")

    def parse_items_from_text(self, text: str) -> List[Dict]:
        """Parse items from raw text when structured data is not available"""
        import re
        items = []

        lines = text.split('\n')
        for line in lines:
            line = line.strip()

            # Skip merchant and summary lines
            if any(keyword in line.lower() for keyword in ['merchant', 'ringkasan', 'pembayaran', 'total', 'subtotal', 'tax']):
                continue

            # Pattern for item lines (description, quantity, price)
            item_patterns = [
                r'^([A-Za-z\s\-\&\.\d]+?)\s+(\d+)\s+([\d,\.]+)$',  # Description Qty Price
                r'^(\d+[xX*]\s*[A-Za-z\s\-\&\.]+?)\s+([\d,\.]+)$',  # Qty x Description Price
                r'^([A-Za-z\s\-\&\.\d]+?)\s+([\d,\.]+)$',  # Description Price (qty = 1)
            ]

            for pattern in item_patterns:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    try:
                        groups = match.groups()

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

                        if description and price > 0:
                            items.append({
                                'description': description,
                                'quantity': quantity,
                                'price': price,
                                'total': quantity * price
                            })
                            break
                    except (ValueError, IndexError):
                        continue

        return items

    def extract_totals_from_text(self, text: str) -> Dict:
        """Extract totals from raw text"""
        import re

        result = {
            'subtotal': 0,
            'service_charge': 0,
            'tax': 0,
            'total': 0
        }

        lines = text.split('\n')
        for line in lines:
            line = line.lower().strip()

            # Look for total amounts
            if 'total' in line:
                # Extract numbers from the line
                numbers = re.findall(r'[\d,\.]+', line)
                for num_str in numbers:
                    amount = self.parse_price(num_str)
                    if amount > result['total']:
                        result['total'] = amount

        return result

    def extract_datetime_from_text(self, text: str) -> Dict:
        """Extract date and time from raw text"""
        import re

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

        return {'date': date_found, 'time': time_found}

    def parse_price(self, price_str: str) -> float:
        """Parse price string dengan berbagai format"""
        if not price_str:
            return 0.0

        # Remove currency symbols and spaces
        import re
        cleaned = re.sub(r'[^\d,\.]', '', price_str)

        if not cleaned:
            return 0.0

        # Indonesian format handling
        if cleaned.count('.') == 1 and cleaned.count(',') == 0:
            parts = cleaned.split('.')
            if len(parts[0]) <= 3 and len(parts[1]) == 3:
                cleaned = cleaned.replace('.', '')
            else:
                pass  # Keep as is
        elif cleaned.count('.') > 1 and cleaned.count(',') == 0:
            cleaned = cleaned.replace('.', '')
        elif cleaned.count(',') == 1 and cleaned.count('.') == 0:
            parts = cleaned.split(',')
            if len(parts[1]) == 3:
                cleaned = cleaned.replace(',', '')
            else:
                cleaned = cleaned.replace(',', '.')
        elif cleaned.count('.') > 1 and cleaned.count(',') == 1:
            cleaned = cleaned.replace('.', '').replace(',', '.')
        elif cleaned.count(',') > 1 and cleaned.count('.') == 0:
            cleaned = cleaned.replace(',', '')

        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    def get_fallback_result(self, error_message: str) -> Dict:
        """
        Return fallback result saat Asprise API gagal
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
            'raw_text': f'Error: {error_message}',
            'lines': [],
            'ocr_method': 'asprise_api_failed',
            'processing_timestamp': datetime.now().isoformat(),
            'error': error_message,
            'suggested_split': 0,
            'currency': 'IDR',
            'success': False
        }

    def process_receipt(self, image_path: str, languages: List[str] = None) -> Dict:
        """
        Main processing function (interface compatibility)
        """
        return self.process_receipt_with_asprise(image_path)