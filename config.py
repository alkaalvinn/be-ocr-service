import os
from dotenv import load_dotenv
from typing import Dict

# Load environment variables at module level
load_dotenv()

class Config:
    """Konfigurasi aplikasi OCR Service"""

    # Flask Configuration
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here'

    # File Upload Configuration
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER') or 'uploads'
    TEMP_FOLDER = os.environ.get('TEMP_FOLDER') or 'temp'
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))  # 16MB

    # Allowed file extensions
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff', 'webp'}

    # OCR Configuration
    OCR_SPACE_API_KEY = os.environ.get('OCR_SPACE_API_KEY')
    OCR_SPACE_API_URL = os.environ.get('OCR_SPACE_API_URL', 'https://api.ocr.space/parse/image')
    DEFAULT_LANGUAGES = ['eng', 'ind']  # English dan Indonesian

    # Image Processing Configuration
    IMAGE_QUALITY = {
        'contrast_enhancement': True,
        'denoising': True,
        'adaptive_threshold': True,
        'morphological_ops': True
    }

    # Regex Patterns Configuration
    MERCHANT_PATTERNS = [
        r'^([A-Z][A-Z\s&\-\.,\'"]+)$',
        r'^([A-Za-z][A-Za-z\s&\-\.,\'"]+?)\s+(RESTAURANT|CAFE|COFFEE|SHOP|STORE|BAKERY|WARUNG|RUMAH MAKAN|KEDAI)',
        r'^(PT\s+[^0-9\n]+)',
        r'^(CV\s+[^0-9\n]+)',
    ]

    DATE_PATTERNS = [
        r'\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b',
        r'\b(\d{4}[-/]\d{1,2}[-/]\d{1,2})\b',
        r'\b(\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})\b',
        r'\b(\d{1,2}\s+(Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember)\s+\d{2,4})\b',
        r'\b((Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{2,4})\b',
    ]

    TIME_PATTERNS = [
        r'\b(\d{1,2}:\d{2}\s*(AM|PM|am|pm))\b',
        r'\b(\d{1,2}:\d{2})\b',
        r'\b(\d{1,2}:\d{2}:\d{2})\b',
    ]

    # Tax Configuration
    COMMON_TAX_PERCENTAGES = [10, 11, 12]
    DEFAULT_TAX_PERCENTAGE = 11

    # Skip Keywords (untuk mengabaikan baris tertentu)
    SKIP_KEYWORDS = [
        'total', 'subtotal', 'tax', 'pajak', 'service', 'charge', 'vat', 'ppn',
        'cash', 'change', 'tunai', 'kembali', 'discount', 'diskon', 'payment',
        'pembayaran', 'thank you', 'terima kasih', 'receipt', 'struk'
    ]

    # API Configuration
    API_VERSION = 'v1'
    CORS_ORIGINS = ['*']  # Dapat disesuaikan untuk production

    # Logging Configuration
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = os.environ.get('LOG_FILE', 'ocr_service.log')

    @staticmethod
    def init_app(app):
        """Initialize Flask application with configuration"""
        # Validate API key
        if not Config.OCR_SPACE_API_KEY:
            raise ValueError("OCR_SPACE_API_KEY environment variable is required. Please set it in your .env file.")

        # Buat folder jika belum ada
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(Config.TEMP_FOLDER, exist_ok=True)

        # OCR Space API configuration
        app.config['OCR_SPACE_API_KEY'] = Config.OCR_SPACE_API_KEY
        app.config['OCR_SPACE_API_URL'] = Config.OCR_SPACE_API_URL

class DevelopmentConfig(Config):
    """Konfigurasi untuk development"""
    DEBUG = True
    LOG_LEVEL = 'DEBUG'

class ProductionConfig(Config):
    """Konfigurasi untuk production"""
    DEBUG = False
    LOG_LEVEL = 'WARNING'
    # Di production, batasi CORS origins
    CORS_ORIGINS = ['http://localhost:3000', 'https://yourdomain.com']

class TestingConfig(Config):
    """Konfigurasi untuk testing"""
    TESTING = True
    UPLOAD_FOLDER = 'test_uploads'
    TEMP_FOLDER = 'test_temp'

# Dictionary untuk memilih konfigurasi
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}