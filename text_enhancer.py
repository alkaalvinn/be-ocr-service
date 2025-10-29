import re
from typing import Dict, List, Any
from datetime import datetime

class TextEnhancer:
    """
    Manual text enhancement untuk hasil OCR struk pembayaran
    Menggunakan rule-based processing tanpa AI/ML
    """

    def __init__(self):
        # Common typo corrections for Indonesian
        self.typo_corrections = {
            # Food items
            'nasi gorong': 'nasi goreng',
            'nasi goreong': 'nasi goreng',
            'mie ayam': 'mie ayam',
            'mie rebus': 'mie rebus',
            'guleh': 'gulai',
            'gulaih': 'gulai',
            'sate': 'sate',
            'sateh': 'sate',
            'es teh': 'es teh',
            'teh manis': 'teh manis',
            'kopi hitam': 'kopi hitam',
            'jus buah': 'jus buah',
            'air mineral': 'air mineral',

            # Common OCR mistakes (only specific patterns)
            'gor0ng': 'goreng',
            'g0reng': 'goreng',
            'ayam': 'ayam',
            'teh': 'teh',
            'warung': 'warung',
            'kedai': 'kedai',
        }

        # Merchant name patterns
        self.merchant_keywords = {
            'restaurant': ['RESTAURANT', 'RUMAH MAKAN', 'KEDAI', 'WARUNG'],
            'cafe': ['CAFE', 'KEDAI KOPI', 'KOPI SHOP', 'COFFEE SHOP'],
            'shop': ['TOKO', 'STORE', 'MINIMARKET'],
            'bakery': ['BAKERY', 'ROT', 'KUE'],
        }

        # Item category detection
        self.food_keywords = [
            'nasi', 'mie', 'ayam', 'sapi', 'ikan', 'telur', 'sayur', 'buah', 'makanan',
            'snack', 'goreng', 'bakar', 'rebus', 'sup', 'soto', 'sate', 'gado', 'pecel',
            'spesial', 'khusus', 'istimewa'
        ]

        self.beverage_keywords = [
            'teh', 'kopi', 'susu', 'air', 'minuman', 'es', 'hot', 'cold'
        ]

        # Special case: juice is food category in Indonesian context
        self.juice_keywords = ['jus', 'juice']

        # Price ranges for validation (in Rupiah)
        self.price_ranges = {
            'food': {'min': 5000, 'max': 150000},
            'beverage': {'min': 3000, 'max': 50000},
            'snack': {'min': 2000, 'max': 30000}
        }

    def enhance_ocr_result(self, ocr_data: Dict) -> Dict:
        """
        Enhance OCR results menggunakan manual rule-based processing
        """
        try:
            enhanced_data = ocr_data.copy()
            corrections_made = []

            # Enhance merchant name
            if enhanced_data.get('merchant') and enhanced_data['merchant'] != 'Unknown Merchant':
                original_merchant = enhanced_data['merchant']
                enhanced_merchant = self.enhance_merchant_name(original_merchant)
                if enhanced_merchant != original_merchant:
                    enhanced_data['merchant'] = enhanced_merchant
                    corrections_made.append(f"Merchant name corrected: '{original_merchant}' → '{enhanced_merchant}'")

            # Enhance items
            if enhanced_data.get('items'):
                original_items = enhanced_data['items'].copy()
                enhanced_items = []

                for item in original_items:
                    enhanced_item = self.enhance_item(item)
                    enhanced_items.append(enhanced_item)

                    # Check if item was significantly changed
                    if enhanced_item.get('description') != item.get('description'):
                        corrections_made.append(f"Item name corrected: '{item.get('description')}' → '{enhanced_item.get('description')}'")

                enhanced_data['items'] = enhanced_items

            # Enhance totals
            enhanced_totals = self.enhance_totals(enhanced_data.get('totals', {}))
            if enhanced_totals != enhanced_data.get('totals', {}):
                original_total = enhanced_data.get('totals', {}).get('total', 0)
                new_total = enhanced_totals.get('total', 0)
                if abs(new_total - original_total) > 100:  # Only log if significant change
                    corrections_made.append(f"Total calculation adjusted: {original_total} → {new_total}")
                enhanced_data['totals'] = enhanced_totals

            # Add enhancement metadata
            enhanced_data['enhanced_manually'] = True
            enhanced_data['enhancement_timestamp'] = datetime.now().isoformat()
            enhanced_data['corrections_made'] = corrections_made

            return enhanced_data

        except Exception as e:
            print(f"[ERROR] Manual enhancement failed: {str(e)}")
            return ocr_data

    def enhance_merchant_name(self, merchant_name: str) -> str:
        """Enhance merchant name with proper formatting"""
        if not merchant_name or merchant_name == 'Unknown Merchant':
            return merchant_name

        # Remove extra spaces and clean up
        merchant = merchant_name.strip()

        # Title case for proper formatting
        merchant = ' '.join(word.capitalize() for word in merchant.split())

        # Fix common OCR mistakes in merchant names
        for typo, correction in self.typo_corrections.items():
            merchant = merchant.lower().replace(typo, correction)

        # Capitalize again after corrections
        merchant = ' '.join(word.capitalize() for word in merchant.split())

        return merchant

    def enhance_item(self, item: Dict) -> Dict:
        """Enhance individual item with validation and normalization"""
        enhanced_item = item.copy()

        # Enhance item name
        if enhanced_item.get('description'):
            original_name = enhanced_item['description']
            enhanced_name = self.enhance_item_name(original_name)
            enhanced_item['description'] = enhanced_name

            # Add item category
            enhanced_item['category'] = self.detect_item_category(enhanced_name)

        # Validate and enhance pricing
        if enhanced_item.get('price'):
            enhanced_item['unit_price'] = enhanced_item['price']
            enhanced_item['total_price'] = enhanced_item['price']

        # Validate quantity
        if enhanced_item.get('quantity') and enhanced_item['quantity'] <= 0:
            enhanced_item['quantity'] = 1

        # Calculate total if unit_price and quantity are available
        if enhanced_item.get('unit_price') and enhanced_item.get('quantity'):
            enhanced_item['total_price'] = enhanced_item['unit_price'] * enhanced_item['quantity']

        # Validate price reasonableness
        if enhanced_item.get('category') and enhanced_item.get('unit_price'):
            if not self.is_price_reasonable(enhanced_item['unit_price'], enhanced_item['category']):
                print(f"[WARNING] Unusual price detected: {enhanced_item['description']} - Rp {enhanced_item['unit_price']}")

        return enhanced_item

    def enhance_item_name(self, item_name: str) -> str:
        """Enhance item name with typo corrections"""
        if not item_name:
            return item_name

        # Remove extra spaces and clean up
        name = item_name.strip()

        # Fix common OCR mistakes
        for typo, correction in self.typo_corrections.items():
            name = name.lower().replace(typo, correction)

        # Convert to title case
        name = ' '.join(word.capitalize() for word in name.split())

        # Fix common food name patterns
        name = re.sub(r'\bNasi\s*Gorong\b', 'Nasi Goreng', name, flags=re.IGNORECASE)
        name = re.sub(r'\bMie\s*Ayam\b', 'Mie Ayam', name, flags=re.IGNORECASE)
        name = re.sub(r'\bEs\s*Teh\b', 'Es Teh', name, flags=re.IGNORECASE)
        name = re.sub(r'\bKopi\s*Hitam\b', 'Kopi Hitam', name, flags=re.IGNORECASE)

        return name

    def detect_item_category(self, item_name: str) -> str:
        """Detect item category based on name"""
        if not item_name:
            return 'unknown'

        name_lower = item_name.lower()

        # Check for juice first (in Indonesian context, juice is food)
        for keyword in self.juice_keywords:
            if keyword in name_lower:
                return 'food'

        # Check for beverages (but not juice)
        for keyword in self.beverage_keywords:
            if keyword in name_lower and keyword not in self.juice_keywords:
                return 'beverage'

        # Check for food items
        for keyword in self.food_keywords:
            if keyword in name_lower:
                return 'food'

        # Default to unknown
        return 'unknown'

    def is_price_reasonable(self, price: float, category: str) -> bool:
        """Check if price is reasonable for the category"""
        if category in self.price_ranges:
            price_range = self.price_ranges[category]
            return price_range['min'] <= price <= price_range['max']
        return True  # Allow unknown category prices

    def enhance_totals(self, totals: Dict) -> Dict:
        """Enhance totals with validation and calculation"""
        enhanced_totals = totals.copy()

        # Extract values
        subtotal = float(enhanced_totals.get('subtotal', 0))
        service_charge = float(enhanced_totals.get('service_charge', 0))
        tax = float(enhanced_totals.get('tax', 0))
        tax_percentage = int(enhanced_totals.get('tax_percentage', 0))
        total = float(enhanced_totals.get('total', 0))

        # Calculate tax if percentage is provided but tax amount is missing
        if tax_percentage > 0 and tax == 0 and subtotal > 0:
            calculated_tax = subtotal * (tax_percentage / 100)
            enhanced_totals['tax'] = calculated_tax
            print(f"[INFO] Calculated tax from percentage: {tax_percentage}% of {subtotal} = {calculated_tax}")

        # Calculate total if components are available
        if total == 0 and (subtotal > 0 or service_charge > 0 or tax > 0):
            calculated_total = subtotal + service_charge + tax
            enhanced_totals['total'] = calculated_total
            print(f"[INFO] Calculated total: {subtotal} + {service_charge} + {tax} = {calculated_total}")

        # Validate totals consistency
        calculated_total = subtotal + service_charge + tax
        if total > 0 and abs(calculated_total - total) > 100:  # Allow small rounding differences
            print(f"[WARNING] Totals inconsistency detected. Expected: {calculated_total}, Got: {total}")

        # Validate tax percentage
        if tax_percentage == 0 and tax > 0 and subtotal > 0:
            calculated_percentage = int((tax / subtotal) * 100)
            if 1 <= calculated_percentage <= 20:  # Reasonable tax range
                enhanced_totals['tax_percentage'] = calculated_percentage
                print(f"[INFO] Detected tax percentage: {calculated_percentage}%")

        return enhanced_totals

# Global instance for reuse
text_enhancer = TextEnhancer()

def enhance_ocr_manually(ocr_data: Dict) -> Dict:
    """
    Convenience function to enhance OCR data with manual processing
    """
    return text_enhancer.enhance_ocr_result(ocr_data)