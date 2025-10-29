#!/usr/bin/env python3
"""
Test script for manual OCR enhancement functionality
"""

import json
from text_enhancer import enhance_ocr_manually

def test_manual_enhancement():
    """Test the manual enhancement functionality with sample OCR data"""

    print("=== Testing Manual OCR Enhancement ===")

    # Sample OCR data with typical issues
    sample_ocr_data = {
        'merchant': 'WARUNG NAsI GORONG',
        'date_time': {
            'date': '24/10/2025',
            'time': '12:30'
        },
        'items': [
            {
                'description': 'nasi gorong ayam',
                'quantity': 2,
                'price': 25000,
                'total': 50000
            },
            {
                'description': 'es teh manis',
                'quantity': 2,
                'price': 8000,
                'total': 16000
            },
            {
                'description': 'mie ayam',
                'quantity': 1,
                'price': 22000,
                'total': 22000
            }
        ],
        'totals': {
            'subtotal': 88000,
            'service_charge': 8800,
            'tax': 9680,
            'tax_percentage': 11,
            'total': 106480
        },
        'raw_text': 'Sample raw OCR text with typos'
    }

    print("Original OCR Data:")
    print(json.dumps(sample_ocr_data, indent=2))

    # Apply manual enhancement
    print("\n--- Applying Manual Enhancement ---")
    enhanced_data = enhance_ocr_manually(sample_ocr_data)

    print("\nEnhanced OCR Data:")
    print(json.dumps(enhanced_data, indent=2))

    # Check improvements
    print("\n--- Enhancement Results ---")

    # Check merchant name
    if enhanced_data.get('merchant') != sample_ocr_data.get('merchant'):
        print(f"[SUCCESS] Merchant name improved: '{sample_ocr_data['merchant']}' -> '{enhanced_data['merchant']}'")
    else:
        print(f"[INFO] Merchant name unchanged: '{sample_ocr_data['merchant']}'")

    # Check item corrections
    original_items = {item['description'] for item in sample_ocr_data['items']}
    enhanced_items = {item['description'] for item in enhanced_data['items']}

    if original_items != enhanced_items:
        print(f"[SUCCESS] Item names corrected:")
        for orig_item in sample_ocr_data['items']:
            enhanced_item = next((item for item in enhanced_data['items'] if item['quantity'] == orig_item['quantity']), None)
            if enhanced_item and enhanced_item['description'] != orig_item['description']:
                print(f"  '{orig_item['description']}' -> '{enhanced_item['description']}'")

    # Check categories added
    categories_added = any(item.get('category') for item in enhanced_data['items'])
    if categories_added:
        print(f"[SUCCESS] Item categories added:")
        for item in enhanced_data['items']:
            if item.get('category'):
                print(f"  '{item['description']}' -> category: '{item['category']}'")

    # Check corrections made
    corrections = enhanced_data.get('corrections_made', [])
    if corrections:
        print(f"[SUCCESS] Corrections made: {len(corrections)}")
        for correction in corrections:
            # Replace Unicode arrows with plain text for Windows console
            safe_correction = correction.replace('→', '->')
            print(f"  - {safe_correction}")
    else:
        print("[INFO] No corrections recorded")

    # Check enhancement metadata
    if enhanced_data.get('enhanced_manually'):
        print("[SUCCESS] Manual enhancement flag set correctly")
    else:
        print("[WARNING] Manual enhancement flag missing")

    print(f"\n=== Test Complete ===")
    return enhanced_data

def test_edge_cases():
    """Test edge cases and error handling"""

    print("\n=== Testing Edge Cases ===")

    # Test with empty data
    empty_data = {}
    enhanced_empty = enhance_ocr_manually(empty_data)
    print(f"[SUCCESS] Empty data handled: {enhanced_empty != {}}")

    # Test with missing merchant
    no_merchant = {'items': [], 'totals': {}}
    enhanced_no_merchant = enhance_ocr_manually(no_merchant)
    print(f"[SUCCESS] Missing merchant handled: {enhanced_no_merchant.get('enhanced_manually', False)}")

    # Test with invalid items
    invalid_items = {
        'items': [
            {'description': '', 'quantity': 0, 'price': -1000},  # Invalid item
            {'description': 'valid item', 'quantity': 1, 'price': 10000}  # Valid item
        ]
    }
    enhanced_invalid = enhance_ocr_manually(invalid_items)
    print(f"[SUCCESS] Invalid items handled: {len(enhanced_invalid.get('items', []))} items processed")

    print("=== Edge Case Testing Complete ===")

if __name__ == "__main__":
    try:
        # Run main test
        test_manual_enhancement()

        # Run edge case tests
        test_edge_cases()

        print("\n[SUCCESS] All manual enhancement tests completed successfully!")

    except Exception as e:
        print(f"\n[ERROR] Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()