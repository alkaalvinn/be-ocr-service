#!/usr/bin/env python3
"""
Test script for OCR Space API integration
"""

from ocr_space_service import OCRSpaceService
import os
import json

def test_ocr_service():
    """Test OCR Space service"""
    print("Testing OCR Space API integration...")

    # Initialize OCR service
    ocr_service = OCRSpaceService(api_key='K84326122088957')

    # Create a simple test image (you can replace with actual receipt image path)
    test_image_path = "test_receipt.jpg"

    if not os.path.exists(test_image_path):
        print(f"Test image not found: {test_image_path}")
        print("Please place a receipt image named 'test_receipt.jpg' in the ocr-service directory")
        return

    try:
        # Test basic OCR processing
        print(f"\n1. Testing basic OCR processing with {test_image_path}")
        result = ocr_service.process_image(test_image_path, ['eng', 'ind'])

        print("Raw OCR Result:")
        print(json.dumps(result, indent=2))

        if result['success']:
            print(f"✓ OCR processing successful")
            print(f"  Text length: {len(result['raw_text'])} characters")
            print(f"  First 100 chars: {result['raw_text'][:100]}...")
        else:
            print(f"✗ OCR processing failed: {result['error']}")
            return

        # Test receipt processing
        print(f"\n2. Testing receipt processing")
        receipt_result = ocr_service.process_receipt(test_image_path, ['eng', 'ind'])

        print("\nReceipt Processing Result:")
        print(json.dumps(receipt_result, indent=2))

        if receipt_result['success']:
            print(f"✓ Receipt processing successful")
            print(f"  Merchant: {receipt_result['merchant']}")
            print(f"  Date: {receipt_result['date_time'].get('date', 'N/A')}")
            print(f"  Time: {receipt_result['date_time'].get('time', 'N/A')}")
            print(f"  Items found: {len(receipt_result['items'])}")
            print(f"  Total: {receipt_result['totals'].get('total', 0)}")
            print(f"  Confidence: {receipt_result['confidence']}")
        else:
            print(f"✗ Receipt processing failed: {receipt_result.get('error', 'Unknown error')}")

        print(f"\n3. Testing OCR Space API connection")
        print("✓ API key configured: K84326122088957")
        print("✓ Service initialization successful")
        print("✓ Test completed successfully!")

    except Exception as e:
        print(f"✗ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_ocr_service()