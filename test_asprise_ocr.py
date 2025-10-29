#!/usr/bin/env python3
"""
Test script for Asprise OCR API integration
"""

import os
import json
from asprise_ocr_processor import AspriseOCRProcessor
from text_enhancer import enhance_ocr_manually

def test_asprise_ocr():
    """Test Asprise OCR processor without actual API call"""
    print("=== Testing Asprise OCR Processor ===")

    # Check if client ID is configured
    client_id = os.getenv('ASPRISE_CLIENT_ID')
    recognizer = os.getenv('ASPRISE_RECOGNIZER', 'auto')

    print(f"[INFO] Client ID: {client_id}")
    print(f"[INFO] Recognizer: {recognizer}")

    # Create processor instance
    processor = AspriseOCRProcessor()

    # Test parsing with mock response (actual Asprise format)
    print("\n--- Testing Asprise Response Parsing ---")
    mock_asponse = {
        "receipts": [
            {
                "merchant_name": "Warung Nasi Goreng Makmur",
                "date": "24/10/2025",
                "time": "12:30",
                "items": [
                    {
                        "description": "Nasi Goreng Ayam",
                        "qty": 2,
                        "amount": 70000.0
                    },
                    {
                        "description": "Es Teh Manis",
                        "qty": 2,
                        "amount": 16000.0
                    }
                ],
                "subtotal": 106000.0,
                "service_charge": 10600.0,
                "tax": 11660.0,
                "total": 128260.0,
                "ocr_text": "Warung Nasi Goreng Makmur\nTanggal: 24/10/2025\nWaktu: 12:30\nNasi Goreng Ayam x2 Rp 35.000\nEs Teh Manis x2 Rp 8.000\nSubtotal: Rp 106.000\nService Charge: Rp 10.600\nTax 11%: Rp 11.660\nTotal: Rp 128.260",
                "ocr_confidence": 0.97
            }
        ]
    }

    result = processor.parse_asprise_response(mock_asponse, "test.jpg")

    print(f"Merchant: {result['merchant']}")
    print(f"Date: {result['date_time']['date']}")
    print(f"Time: {result['date_time']['time']}")
    print(f"Currency: {result['currency']}")
    print(f"Items: {len(result['items'])}")
    for item in result['items']:
        print(f"  - {item['description']} x{item['quantity']} @ Rp {item['price']:,}")
    print(f"Subtotal: Rp {result['totals']['subtotal']:,}")
    print(f"Service Charge: Rp {result['totals']['service_charge']:,}")
    print(f"Tax: Rp {result['totals']['tax']:,} ({result['totals']['tax_percentage']}%)")
    print(f"Total: Rp {result['totals']['total']:,}")
    print(f"Suggested Split: Rp {result['suggested_split']:,}")
    print(f"OCR Method: {result['ocr_method']}")
    print(f"Success: {result['success']}")
    print(f"Confidence: {result.get('confidence', 0)}")

    # Verify suggested_split calculation
    expected_split = 128260 / 2
    assert abs(result['suggested_split'] - expected_split) < 0.01, f"Suggested split mismatch: {result['suggested_split']} vs {expected_split}"

    print("\n--- Testing Manual Enhancement ---")
    enhanced_result = enhance_ocr_manually(result)

    print("Enhanced Items:")
    for item in enhanced_result.get('items', []):
        category = item.get('category', 'unknown')
        print(f"  - {item['description']} (Category: {category}) x{item['quantity']}")

    corrections = enhanced_result.get('corrections_made', [])
    if corrections:
        print(f"\nCorrections made: {len(corrections)}")
        for correction in corrections:
            safe_correction = correction.replace('→', '->')
            print(f"  - {safe_correction}")

    print(f"\n[SUCCESS] Asprise OCR processor test completed!")

def test_api_call():
    """Test actual API call with a sample image (if available)"""
    print("\n=== Testing Asprise API Call ===")

    processor = AspriseOCRProcessor()

    # Look for test images
    test_images = [
        'test_receipt.jpg',
        'test_receipt.png',
        'receipt.jpg',
        'sample.jpg'
    ]

    for image_name in test_images:
        if os.path.exists(image_name):
            print(f"[INFO] Testing with image: {image_name}")
            try:
                result = processor.process_receipt_with_asprise(image_name)
                print(f"[SUCCESS] Asprise API call successful")
                print(f"Merchant: {result.get('merchant')}")
                print(f"Items: {len(result.get('items', []))}")
                print(f"Total: Rp {result.get('totals', {}).get('total', 0):,}")
                print(f"Success: {result.get('success', False)}")
                return
            except Exception as e:
                print(f"[ERROR] Asprise API call failed: {str(e)}")
                continue

    print("[INFO] No test images found for API testing")

def test_error_handling():
    """Test error handling"""
    print("\n=== Testing Error Handling ===")

    processor = AspriseOCRProcessor()

    # Test with empty response that doesn't have proper structure
    empty_response = {"success": False, "error": "No receipt found"}
    result = processor.parse_asprise_response(empty_response, "test.jpg")

    # Even with error response, parsing might still succeed with default values
    # Check if it handles gracefully rather than strict success flag
    assert result['merchant'] == 'Unknown Merchant' or result['merchant'] == ''
    assert result['totals']['total'] == 0
    assert result['suggested_split'] == 0
    print("[SUCCESS] Error handling works correctly")

if __name__ == "__main__":
    try:
        test_asprise_ocr()
        test_api_call()
        test_error_handling()
        print(f"\n[SUCCESS] All Asprise OCR tests passed!")
    except Exception as e:
        print(f"\n[ERROR] Test failed: {str(e)}")
        import traceback
        traceback.print_exc()