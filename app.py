from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import re
from datetime import datetime
from werkzeug.utils import secure_filename
from config import config
from ocr_space_service import OCRSpaceService

app = Flask(__name__)
CORS(app)

# Configuration will be loaded from config.py
env = os.environ.get('FLASK_ENV', 'development')
app.config.from_object(config[env])

# Initialize configuration
config[env].init_app(app)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def init_ocr_service():
    """Initialize OCR Space service with configuration"""
    api_key = app.config.get('OCR_SPACE_API_KEY')
    api_url = app.config.get('OCR_SPACE_API_URL')
    return OCRSpaceService(api_key=api_key, api_url=api_url)

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'message': 'OCR Service is running'})

@app.route('/ocr', methods=['POST'])
def process_receipt():
    """Process receipt image using OCR Space API"""
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400

        file = request.files['image']

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type'}), 400

        # Save uploaded file
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        try:
            # Initialize OCR Space service
            ocr_service = init_ocr_service()

            # Process receipt with OCR Space API
            print(f"[INFO] Processing receipt with OCR Space API: {filename}")
            ocr_result = ocr_service.process_receipt(filepath, app.config['DEFAULT_LANGUAGES'])

            if not ocr_result['success']:
                return jsonify({
                    'error': 'OCR processing failed',
                    'details': ocr_result.get('error', 'Unknown error')
                }), 500

            # Get raw OCR text for debugging
            raw_ocr_text = ocr_result.get('raw_text', '')

            # Split raw text into lines for better readability
            raw_ocr_lines = raw_ocr_text.split('\n') if raw_ocr_text else []

            # Prepare response data
            response_data = {
                'success': True,
                'data': {
                    'merchant': ocr_result.get('merchant', 'Unknown Merchant'),
                    'date': ocr_result.get('date_time', {}).get('date'),
                    'time': ocr_result.get('date_time', {}).get('time'),
                    'items': ocr_result.get('items', []),
                    'subtotal': ocr_result.get('totals', {}).get('subtotal', 0),
                    'service_charge': ocr_result.get('totals', {}).get('service_charge', 0),
                    'tax': ocr_result.get('totals', {}).get('tax', 0),
                    'tax_percentage': ocr_result.get('totals', {}).get('tax_percentage', 0),
                    'total': ocr_result.get('totals', {}).get('total', 0),
                    'suggested_split': ocr_result.get('suggested_split', 0),
                    'raw_text': ocr_result.get('raw_text', ''),
                    'confidence': ocr_result.get('confidence', 0),
                    'currency': ocr_result.get('currency', 'IDR'),
                    'processing_method': 'OCR Space API'
                }
            }

            print(f"[SUCCESS] OCR processing completed. Items found: {len(response_data['data']['items'])}")
            return jsonify(response_data)

        except Exception as e:
            print(f"[ERROR] OCR processing failed: {str(e)}")
            return jsonify({'error': f'OCR processing error: {str(e)}'}), 500

        finally:
            # Clean up uploaded file
            if os.path.exists(filepath):
                os.remove(filepath)

    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/ocr/batch', methods=['POST'])
def process_multiple_receipts():
    """Process multiple receipt images using OCR Space API"""
    try:
        if 'images' not in request.files:
            return jsonify({'error': 'No image files provided'}), 400

        files = request.files.getlist('images')
        results = []
        ocr_service = init_ocr_service()

        for file in files:
            if file.filename == '' or not allowed_file(file.filename):
                continue

            # Save uploaded file
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)

            try:
                # Process receipt with OCR Space API
                ocr_result = ocr_service.process_receipt(filepath, app.config['DEFAULT_LANGUAGES'])

                if ocr_result['success']:
                    results.append({
                        'merchant': ocr_result.get('merchant', 'Unknown Merchant'),
                        'date': ocr_result.get('date_time', {}).get('date'),
                        'time': ocr_result.get('date_time', {}).get('time'),
                        'items': ocr_result.get('items', []),
                        'subtotal': ocr_result.get('totals', {}).get('subtotal', 0),
                        'service_charge': ocr_result.get('totals', {}).get('service_charge', 0),
                        'tax': ocr_result.get('totals', {}).get('tax', 0),
                        'tax_percentage': ocr_result.get('totals', {}).get('tax_percentage', 0),
                        'total': ocr_result.get('totals', {}).get('total', 0),
                        'confidence': ocr_result.get('confidence', 0),
                        'currency': ocr_result.get('currency', 'IDR')
                    })
                else:
                    results.append({
                        'error': ocr_result.get('error', 'Processing failed'),
                        'filename': filename
                    })

            except Exception as e:
                results.append({
                    'error': str(e),
                    'filename': filename
                })

            finally:
                # Clean up
                if os.path.exists(filepath):
                    os.remove(filepath)

        return jsonify({'success': True, 'data': results})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)