# OCR Service for SplitBill

Aplikasi Flask Python untuk Optical Character Recognition (OCR) khusus untuk memproses struk pembayaran (bill/receipt). Aplikasi ini menggunakan **OCR Space API** untuk mengenali teks dalam bahasa Inggris dan Indonesia, serta mengekstrak informasi penting dari struk.

## Fitur

- **OCR Space API Integration**: Menggunakan API eksternal untuk hasil OCR yang lebih akurat
- **Multi-language Support**: Mendukung bahasa Inggris dan Indonesia
- **Smart Information Extraction**:
  - Nama merchant/cafe/restoran
  - Tanggal dan waktu transaksi
  - Daftar item dengan jumlah dan harga
  - Total pembayaran
  - Service charge (jika ada)
  - Pajak dengan persentase (jika ada)
- **RESTful API**: Mudah diintegrasikan dengan aplikasi frontend
- **Batch Processing**: Dapat memproses multiple images sekaligus
- **No Local OCR Installation Required**: Tidak perlu install Tesseract atau OCR engine lokal

## Instalasi

### Prerequisites

1. Python 3.8+
2. **OCR Space API Key** (sudah dikonfigurasi dengan key: `K84326122088957`)
3. Koneksi internet (untuk mengakses OCR Space API)

### Setup Python Environment

```bash
# Clone atau download project
cd ocr-service

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Menjalankan Aplikasi

### Development Mode
```bash
python app.py
```

Atau menggunakan environment variable:
```bash
# Windows:
set FLASK_ENV=development
python app.py

# macOS/Linux:
export FLASK_ENV=development
python app.py
```

Aplikasi akan berjalan di `http://localhost:5000`

## API Endpoints

### 1. Health Check
```http
GET /health
```

Response:
```json
{
  "status": "healthy",
  "message": "OCR Service is running"
}
```

### 2. Process Single Receipt
```http
POST /ocr
Content-Type: multipart/form-data
```

Body:
- `image`: Image file (png, jpg, jpeg, gif, bmp, tiff)

Response:
```json
{
  "success": true,
  "data": {
    "merchant": "Starbucks Coffee",
    "date": "24/10/2025",
    "time": "10:30",
    "items": [
      {
        "description": "Cappuccino",
        "quantity": 2,
        "unit_price": 45000.0,
        "total_price": 90000.0
      },
      {
        "description": "Croissant",
        "quantity": 1,
        "unit_price": 35000.0,
        "total_price": 35000.0
      }
    ],
    "subtotal": 125000.0,
    "service_charge": 12500.0,
    "tax": 13750.0,
    "tax_percentage": 11,
    "total": 151250.0
  }
}
```

### 3. Process Multiple Receipts
```http
POST /ocr/batch
Content-Type: multipart/form-data
```

Body:
- `images`: Multiple image files

Response:
```json
{
  "success": true,
  "data": [
    {
      "merchant": "Restaurant 1",
      "items": [...],
      "total": 150000.0
    },
    {
      "merchant": "Cafe 2",
      "items": [...],
      "total": 75000.0
    }
  ]
}
```

## Konfigurasi

### Environment Variables

⚠️ **Security Note**: API key sekarang disimpan di `.env` file untuk keamanan

Copy `.env.example` ke `.env` dan konfigurasikan:
```bash
copy .env.example .env
```

| Variable | Required | Description |
|----------|----------|-------------|
| `OCR_SPACE_API_KEY` | ✅ Yes | OCR Space API key (dapatkan dari ocr.space) |
| `OCR_SPACE_API_URL` | No | OCR Space API endpoint (default: https://api.ocr.space/parse/image) |
| `FLASK_ENV` | No | Environment (development/production) |
| `SECRET_KEY` | No | Flask secret key |
| `UPLOAD_FOLDER` | No | Folder untuk upload files (default: uploads) |
| `TEMP_FOLDER` | No | Folder untuk temporary files (default: temp) |
| `MAX_CONTENT_LENGTH` | No | Maximum file size (default: 16MB) |
| `LOG_LEVEL` | No | Logging level (default: INFO) |

### Security Improvements

✅ **API Key Protection**: API key disimpan di environment variables, tidak di kode
✅ **Input Validation**: Validasi file type, size, dan content
✅ **Automatic Cleanup**: File uploaded otomatis dihapus setelah processing
✅ **Error Handling**: Proper error response tanpa expose sensitive information
✅ **CORS Configuration**: Dapat dikonfigurasi untuk production use

### File Configuration

Konfigurasi detail dapat diubah di file `config.py`:

```python
# Menambahkan pola regex baru
MERCHANT_PATTERNS = [
    r'^([A-Z][A-Z\s&\-\.,\'"]+)$',
    # ... tambahkan pattern lainnya
]

# Mengubah persentase pajak umum
COMMON_TAX_PERCENTAGES = [10, 11, 12]

# Menambahkan keywords untuk skip
SKIP_KEYWORDS.extend(['keyword1', 'keyword2'])
```

## Integrasi dengan Frontend

### JavaScript Example

```javascript
async function processReceipt(imageFile) {
  const formData = new FormData();
  formData.append('image', imageFile);

  try {
    const response = await fetch('http://localhost:5000/ocr', {
      method: 'POST',
      body: formData
    });

    const result = await response.json();

    if (result.success) {
      console.log('Processed receipt:', result.data);
      return result.data;
    } else {
      throw new Error('Processing failed');
    }
  } catch (error) {
    console.error('Error:', error);
    throw error;
  }
}

// Usage
const fileInput = document.getElementById('receipt-image');
fileInput.addEventListener('change', async (e) => {
  const file = e.target.files[0];
  if (file) {
    const receiptData = await processReceipt(file);
    // Process receipt data...
  }
});
```

### React Example

```jsx
import React, { useState } from 'react';

function ReceiptUploader() {
  const [processing, setProcessing] = useState(false);
  const [receiptData, setReceiptData] = useState(null);

  const handleFileUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    setProcessing(true);

    try {
      const formData = new FormData();
      formData.append('image', file);

      const response = await fetch('http://localhost:5000/ocr', {
        method: 'POST',
        body: formData
      });

      const result = await response.json();

      if (result.success) {
        setReceiptData(result.data);
      } else {
        alert('Failed to process receipt');
      }
    } catch (error) {
      console.error('Error:', error);
      alert('Error processing receipt');
    } finally {
      setProcessing(false);
    }
  };

  return (
    <div>
      <input
        type="file"
        accept="image/*"
        onChange={handleFileUpload}
        disabled={processing}
      />

      {processing && <p>Processing receipt...</p>}

      {receiptData && (
        <div>
          <h3>{receiptData.merchant}</h3>
          <p>Date: {receiptData.date}</p>
          <ul>
            {receiptData.items.map((item, index) => (
              <li key={index}>
                {item.description} x{item.quantity} - Rp {item.total_price}
              </li>
            ))}
          </ul>
          <p>Total: Rp {receiptData.total}</p>
        </div>
      )}
    </div>
  );
}

export default ReceiptUploader;
```

## Testing

### Test dengan Postman/Insomnia

1. Create new request
2. Method: POST
3. URL: `http://localhost:5000/ocr`
4. Body: form-data
   - Key: `image`
   - Type: File
   - Value: pilih file gambar struk

### Test dengan cURL

```bash
# Test single image
curl -X POST -F "image=@receipt.jpg" http://localhost:5000/ocr

# Test health
curl http://localhost:5000/health
```

## Troubleshooting

### Common Issues

1. **Missing API Key**
   ```
   ValueError: OCR_SPACE_API_KEY environment variable is required
   ```
   Solution:
   - Copy `.env.example` ke `.env`
   - Tambahkan API key di file `.env`

2. **API Connection Error**
   ```
   API request failed: Connection timeout
   ```
   Solution: Periksa koneksi internet dan pastikan API key valid

3. **Invalid API Key**
   ```
   OCR Space API Error: Invalid API key
   ```
   Solution: Periksa API key di `.env` file

3. **Low OCR Accuracy**
   - Pastikan gambar berkualitas baik (tidak blur, cukup cahaya)
   - Coba rotate gambar agar teks sejajar horizontal
   - Gunakan format gambar yang didukung (PNG, JPG, JPEG)
   - **Updated**: Enhanced patterns untuk format Rupiah Indonesia

4. **Currency Recognition Issues**
   - Backend sekarang lebih akurat mengenali format Rupiah (Rp 1.234,56)
   - Support untuk format dengan/tanpa prefix "Rp"
   - Handle titik sebagai thousand separator dan koma sebagai decimal

5. **API Rate Limit**
   ```
   OCR Space API Error: Rate limit exceeded
   ```
   Solution: Tunggu beberapa saat sebelum mencoba lagi

5. **Memory Issues**
   - Kurangi MAX_CONTENT_LENGTH di config
   - Bersihkan folder uploads dan temp secara berkala

### Debug Mode

Enable debug mode untuk detail logging:
```bash
export LOG_LEVEL=DEBUG
python app.py
```

## Deployment

### Production Deployment

1. Set environment variables:
```bash
export FLASK_ENV=production
export SECRET_KEY='your-production-secret-key'
export LOG_LEVEL=WARNING
```

2. Gunakan WSGI server (Gunicorn, uWSGI):
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

3. Setup reverse proxy (Nginx) untuk production

### Docker Deployment

```dockerfile
FROM python:3.9-slim

# Install Tesseract
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-ind \
    libgl1-mesa-glx \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

## Contributing

1. Fork repository
2. Create feature branch
3. Make changes
4. Add tests
5. Submit pull request

## License

MIT License

## Recent Improvements

### Security & Configuration
- ✅ **Environment Variables**: API key disimpan di `.env` file untuk keamanan
- ✅ **API Key Validation**: Validasi API key saat startup
- ✅ **Template Configuration**: Tambahkan `.env.example` sebagai template

### OCR Accuracy Improvements - 🎉 BREAKTHROUGH!
- ✅ **Smart Unit Price Detection**: Otomatis bedakan harga per item vs total harga
  - "Es Teh 2 6,000" → Unit: 3,000, Total: 6,000 ✓
  - "Nasi Goreng 1 25,000" → Unit: 25,000, Total: 25,000 ✓
- ✅ **3-Digit Comma Support**: Format "300,500" → 300.500 (tiga ratus ribu lima ratus)
- ✅ **Millions Format Support**: Format "1.000,000" → 1.000.000 (satu juta)
- ✅ **Multi-line Item Extraction**: Description terpisah dari quantity/price
- ✅ **Enhanced Indonesian Currency Support**: Format Rupiah (Rp 1.234,567)
- ✅ **Better Item Extraction**: Pola regex komprehensif untuk struk Indonesia
- ✅ **Improved Tax Detection**: Support untuk berbagai format pajak (PPN, VAT, etc.)
- ✅ **Enhanced Skip Keywords**: Lebih banyak keyword Indonesia untuk filter item

### Technical Improvements
- ✅ **Conservative Smart Price Logic**: Advanced heuristics dengan 4+ indicators untuk deteksi akurat
- ✅ **Multi-Heuristic System**: 7 heuristics untuk membedakan unit price vs total price
- ✅ **Item-Aware Detection**: Context-aware berdasarkan tipe item (murah/sedang/mahal)
- ✅ **Advanced Rupiah Parser**: Smart parsing untuk 3-digit vs decimal comma
- ✅ **Multi-line Processing**: Detection untuk description + quantity/price terpisah
- ✅ **Comprehensive Regex Patterns**: Support berbagai format struk Indonesia
- ✅ **Better Error Messages**: Pesan error yang lebih informatif
- ✅ **Updated Documentation**: README yang lebih lengkap dan jelas
- ✅ **Test Coverage**: Test script untuk validasi parsing accuracy

### 📊 Supported Formats
- ✅ **300,500** → 300.500 (3-digit comma as thousand separator)
- ✅ **1.000,000** → 1.000.000 (millions with dots and comma)
- ✅ **1.000.000** → 1.000.000 (millions with dots only)
- ✅ **10.000** → 10.000 (thousands with dots)
- ✅ **150.000** → 150.000 (thousands with dots)
- ✅ **Rp 25.000** → 25.000 (with currency prefix)
- ✅ **Nasi Goreng** → **2** → **300,500** (multi-line format)
- ✅ **Description** → **Quantity** → **Price** patterns
- ✅ **Ultra-Smart Unit Price Detection**:
  - "Es Teh 2 6,000" → Unit: 3,000, Total: 6,000 ✓
  - "T-bone 500gr 2 1.000.000" → Unit: 500,000, Total: 1,000,000 ✓
  - "Ice tea 3 150.000" → Unit: 150,000, Total: 450,000 ✓
  - "Ayam Bakar 1 25,000" → Unit: 25,000, Total: 25,000 ✓

## Support

Untuk issues atau questions:
- Create issue di repository
- Contact development team