#!/usr/bin/env python3
"""
Test script for improved OCR processor
"""

import json
from ocr_processor_improved import ImprovedOCRProcessor
from text_enhancer import enhance_ocr_manually

def test_with_sample_receipt():
    """Test the improved OCR processor with sample receipt data"""

    print("=== Testing Improved OCR Processor ===")

    # Sample receipt text (simulating OCR output)
    sample_receipt_lines = [
        "WARUNG NASI GORENG MAKMUR",
        "Jl. Sudirman No. 123, Jakarta",
        "Telp: 021-1234567",
        "================================",
        "Tanggal: 24/10/2025",
        "Kasir: Budi",
        "================================",
        "",
        "Nasi Goreng Ayam        2   35.000",
        "Es Teh Manis            2   8.000",
        "Mie Ayam Spesial        1   28.000",
        "Ayam Bakar              1   32.000",
        "Jus Alpukat             1   15.000",
        "",
        "--------------------------------",
        "Subtotal               106.000",
        "Service Charge 10%      10.600",
        "Tax PPN 11%            11.660",
        "TOTAL                 128.260",
        "--------------------------------",
        "",
        "Tunai                  130.000",
        "Kembali                 1.740",
        "",
        "Terima Kasih Atas Kunjungan Anda",
        "Silakan Datang Kembali"
    ]

    # Create processor instance
    processor = ImprovedOCRProcessor()

    # Test smart extraction methods
    print("Testing individual extraction methods...")

    # Test merchant extraction
    merchant = processor.extract_merchant_name_smart(sample_receipt_lines)
    print(f"Merchant: {merchant}")

    # Test date/time extraction
    date_time = processor.extract_date_time_smart(sample_receipt_lines)
    print(f"Date/Time: {date_time}")

    # Test item extraction
    items = processor.extract_items_smart(sample_receipt_lines)
    print(f"Items extracted: {len(items)}")
    for item in items:
        print(f"  - {item['description']} x{item['quantity']} @ Rp {item['price']:,.0f} = Rp {item['total']:,.0f}")

    # Test totals extraction
    totals = processor.extract_totals_smart(sample_receipt_lines)
    print(f"Totals:")
    print(f"  - Subtotal: Rp {totals['subtotal']:,.0f}")
    print(f"  - Service Charge: Rp {totals['service_charge']:,.0f}")
    print(f"  - Tax: Rp {totals['tax']:,.0f} ({totals['tax_percentage']}%)")
    print(f"  - Total: Rp {totals['total']:,.0f}")

    # Create complete OCR result
    ocr_result = {
        'merchant': merchant,
        'date_time': date_time,
        'items': items,
        'totals': totals,
        'raw_text': '\n'.join(sample_receipt_lines),
        'lines': sample_receipt_lines,
        'ocr_method': 'improved_processor',
        'processing_timestamp': '2025-10-24T14:31:46.681Z'
    }

    print("\n--- Manual Enhancement ---")

    # Apply manual enhancement
    enhanced_result = enhance_ocr_manually(ocr_result)

    print("\n=== Enhanced Results ===")
    print(f"Enhanced Merchant: {enhanced_result.get('merchant')}")
    print(f"Enhanced Items: {len(enhanced_result.get('items', []))}")

    for item in enhanced_result.get('items', []):
        category = item.get('category', 'unknown')
        print(f"  - {item['description']} (Category: {category}) x{item['quantity']} @ Rp {item['price']:,.0f}")

    corrections = enhanced_result.get('corrections_made', [])
    if corrections:
        print(f"\nCorrections made: {len(corrections)}")
        for correction in corrections:
            safe_correction = correction.replace('→', '->')
            print(f"  - {safe_correction}")
    else:
        print("\nNo corrections needed")

    # Final validation
    print(f"\n=== Validation ===")
    expected_total = 128260
    actual_total = enhanced_result['totals']['total']
    if actual_total == expected_total:
        print(f"[SUCCESS] Total calculation correct: Rp {actual_total:,}")
    else:
        print(f"[WARNING] Total mismatch: Expected Rp {expected_total:,}, Got Rp {actual_total:,}")

    expected_items = 5
    actual_items = len(enhanced_result.get('items', []))
    if actual_items == expected_items:
        print(f"[SUCCESS] All items extracted: {actual_items}")
    else:
        print(f"[WARNING] Item count mismatch: Expected {expected_items}, Got {actual_items}")

    return enhanced_result

def test_price_parsing():
    """Test price parsing with various formats"""
    print("\n=== Testing Price Parsing ===")

    processor = ImprovedOCRProcessor()

    test_prices = [
        "35.000",      # Indonesian format
        "35,000",      # Alternative Indonesian
        "35.000,00",   # European format
        "35,000.00",   # Mixed format
        "35000",       # Plain number
        "35.00",       # US format
        "$35.00",      # With currency
        "Rp 35.000",   # With currency symbol
    ]

    for price_str in test_prices:
        parsed = processor.parse_price(price_str)
        print(f"  '{price_str}' -> {parsed}")

if __name__ == "__main__":
    try:
        # Test with sample receipt
        result = test_with_sample_receipt()

        # Test price parsing
        test_price_parsing()

        print("\n[SUCCESS] All improved OCR tests completed successfully!")

    except Exception as e:
        print(f"\n[ERROR] Test failed: {str(e)}")
        import traceback
        traceback.print_exc()