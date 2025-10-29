#!/usr/bin/env python3
"""
Debug script for testing regex patterns
"""

import re

def test_patterns():
    """Test the regex patterns with sample data"""

    # Sample lines from receipt
    test_lines = [
        "Subtotal               106.000",
        "Service Charge 10%      10.600",
        "Tax PPN 11%            11.660",
        "TOTAL                 128.260"
    ]

    # Current patterns
    patterns = {
        'subtotal': [
            r'SUB\s*TOTAL[:\s]*([\d,\.]+)',
            r'SUBTOTAL[:\s]*([\d,\.]+)',
            r'JUMLAH[:\s]*([\d,\.]+)',
            r'BERAT[:\s]*([\d,\.]+)',
        ],
        'tax': [
            r'TAX[:\s]*([\d,\.]+)',
            r'PAJAK[:\s]*([\d,\.]+)',
            r'PPN[:\s]*([\d,\.]+)',
            r'VAT[:\s]*([\d,\.]+)',
            r'TAX\s*PPN[:\s]*([\d,\.]+)',
            r'PAJAK\s*PPN[:\s]*([\d,\.]+)',
        ],
        'service_charge': [
            r'SERVICE\s*CHARGE?[:\s]*([\d,\.]+)',
            r'SERVICE[:\s]*([\d,\.]+)',
            r'LAYANAN[:\s]*([\d,\.]+)',
            r'BIAYA\s*SERVICE[:\s]*([\d,\.]+)',
            r'SERVICE\s*CHARGE?\s*\d+%[:\s]*([\d,\.]+)',
        ],
        'total': [
            r'TOTAL[:\s]*([\d,\.]+)',
            r'GRAND\s*TOTAL[:\s]*([\d,\.]+)',
            r'JUMLAH\s*BAYAR[:\s]*([\d,\.]+)',
            r'BAYAR[:\s]*([\d,\.]+)',
            r'AMOUNT[:\s]*([\d,\.]+)',
        ]
    }

    # Improved patterns
    improved_patterns = {
        'subtotal': [
            r'SUB\s*TOTAL\s*([\d,\.]+)',
            r'SUBTOTAL\s*([\d,\.]+)',
            r'JUMLAH\s*([\d,\.]+)',
        ],
        'tax': [
            r'TAX\s*PPN\s*\d+%?\s*([\d,\.]+)',
            r'PAJAK\s*PPN\s*\d+%?\s*([\d,\.]+)',
            r'TAX\s+PPN\s+([\d,\.]+)',
            r'PPN\s*([\d,\.]+)',
            r'VAT\s*([\d,\.]+)',
        ],
        'service_charge': [
            r'SERVICE\s+CHARGE\s+\d+%\s+([\d,\.]+)',
            r'SERVICE\s+CHARGE\s*([\d,\.]+)',
            r'SERVICE\s*\d+%\s*([\d,\.]+)',
        ],
        'total': [
            r'TOTAL\s+([\d,\.]+)',
            r'GRAND\s+TOTAL\s+([\d,\.]+)',
        ]
    }

    print("=== Testing Current Patterns ===")
    for category, pattern_list in patterns.items():
        print(f"\n{category.upper()}:")
        for pattern in pattern_list:
            print(f"  Pattern: {pattern}")
            matches = []
            for line in test_lines:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    matches.append((line, match.group(1)))
            if matches:
                for line, value in matches:
                    print(f"    [MATCH] '{line}' -> {value}")
            else:
                print(f"    [NO MATCHES]")

    print("\n=== Testing Improved Patterns ===")
    for category, pattern_list in improved_patterns.items():
        print(f"\n{category.upper()}:")
        for pattern in pattern_list:
            print(f"  Pattern: {pattern}")
            matches = []
            for line in test_lines:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    matches.append((line, match.group(1)))
            if matches:
                for line, value in matches:
                    print(f"    [MATCH] '{line}' -> {value}")
            else:
                print(f"    [NO MATCHES]")

if __name__ == "__main__":
    test_patterns()