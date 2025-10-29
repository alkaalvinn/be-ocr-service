# Asprise OCR API Setup Instructions

## Overview
This OCR service now uses Asprise API for receipt processing, providing accurate OCR capabilities for receipts from various regions.

## Prerequisites
- Asprise OCR API access (free tier available for testing)
- Python 3.7+
- Internet connection

## Setup Steps

### 1. Get Asprise API Access
1. Visit [Asprise OCR](https://asprise.com/ocr-api)
2. Sign up for a free account or use the test client ID
3. Get your client ID from the dashboard

### 2. Configure API Client ID
Edit the `.env` file in the ocr-service directory:

```bash
# Asprise OCR API Configuration
# Use 'TEST' for testing or your actual client ID
ASPRISE_CLIENT_ID=your_actual_asprise_client_id_here
ASPRISE_RECOGNIZER=auto
```

Replace `your_actual_asprise_client_id_here` with your real client ID from Asprise.

### 3. Install Dependencies
```bash
cd ocr-service
pip install -r requirements.txt
```

### 4. Start the Service
```bash
python run.py
```

The service will start on `http://localhost:5000`

## API Endpoints

### Health Check
```bash
GET /health
```

### Process Receipt
```bash
POST /ocr
Content-Type: multipart/form-data

# Upload image file
curl -X POST http://localhost:5000/ocr \
  -F "image=@receipt.jpg"
```

### Batch Process
```bash
POST /ocr/batch
Content-Type: multipart/form-data

# Upload multiple images
curl -X POST http://localhost:5000/ocr/batch \
  -F "images=@receipt1.jpg" \
  -F "images=@receipt2.jpg"
```

## Supported Image Formats
- JPG/JPEG
- PNG
- BMP
- TIFF
- GIF

## Response Format

```json
{
  "success": true,
  "data": {
    "merchant": "Warung Nasi Goreng Makmur",
    "date": "2025-10-24",
    "time": "12:30",
    "items": [
      {
        "description": "Nasi Goreng Ayam",
        "quantity": 2,
        "price": 35000.0,
        "total": 70000.0,
        "category": "food"
      }
    ],
    "subtotal": 106000.0,
    "service_charge": 10600.0,
    "tax": 11660.0,
    "tax_percentage": 11,
    "total": 128260.0,
    "suggested_split": 64130.0,
    "currency": "IDR",
    "raw_text": "...",
    "enhanced": true,
    "corrections_made": ["..."]
  }
}
```

## Features

### Asprise OCR Processing
- High accuracy OCR using Asprise's advanced models
- Multi-region support (US, CA, JP, SG, or auto)
- Automatic receipt structure understanding
- Currency detection and conversion

### Manual Enhancement
- Typo correction for Indonesian food names
- Price validation and formatting
- Item categorization (food vs beverage)
- Merchant name enhancement

### Smart Parsing
- Indonesian price format support (35.000 → 35,000)
- Tax percentage detection
- Service charge identification
- Item quantity and price extraction
- Suggested split calculation (total ÷ 2)

## Configuration Options

### Client ID
- **TEST**: Free testing with limited features
- **Your Client ID**: Full access with your Asprise account

### Recognizer Options
- **auto**: Automatic region detection (recommended)
- **US**: United States receipts
- **CA**: Canadian receipts
- **JP**: Japanese receipts
- **SG**: Singapore receipts

## Error Handling

### API Key Issues
```
[ERROR] API Error: 401
```
- Check ASPRISE_CLIENT_ID in .env file
- Verify client ID is valid and active

### Network Issues
```
[ERROR] Failed to connect to Asprise API
```
- Check internet connection
- Verify API endpoint is accessible

### Processing Errors
```
[ERROR] Asprise API Error: 400
```
- Check image format is supported
- Verify image file size (max 16MB)
- Ensure image is clear and readable

## Testing

### Test Parsing Functions
```bash
python test_asprise_ocr.py
```

### Test API (requires internet connection)
```bash
# Set client ID in environment or .env file
export ASPRISE_CLIENT_ID=TEST

# Run test
python test_asprise_ocr.py
```

## Troubleshooting

### Common Issues

1. **Client ID Not Found**
   - Verify `.env` file exists in ocr-service directory
   - Check ASPRISE_CLIENT_ID is correctly set
   - Restart the service after changing .env

2. **Connection Timeout**
   - Check internet connection
   - Verify API endpoint URL
   - Check firewall settings

3. **Image Processing Errors**
   - Ensure image is clear and well-lit
   - Check image format is supported
   - Verify image file size (max 16MB)

4. **Service Not Starting**
   - Check Python version (3.7+ required)
   - Verify all dependencies installed
   - Check port 5000 is not in use

## Performance

- **Processing Time**: ~3-8 seconds per receipt
- **Concurrent Requests**: Supports multiple simultaneous requests
- **Memory Usage**: ~50-100MB per request
- **Free Tier Limits**: Check Asprise documentation for current limits

## Support

For issues related to:
- API setup and configuration
- Asprise OCR usage
- Error troubleshooting

Check the service logs for detailed error information or visit [Asprise OCR Documentation](https://asprise.com/ocr-api/help).

## Advanced Usage

### Custom Recognizer
For specific regions, you can set the recognizer:
```bash
ASPRISE_RECOGNIZER=SG  # For Singapore receipts
```

### Custom Reference Numbers
The service automatically generates unique reference numbers for each request:
```bash
ref_no: 'ocr_splitbill_20251024_143022'
```

### Error Recovery
The service includes fallback mechanisms when:
- Asprise API is unavailable
- Invalid API responses
- Network timeouts