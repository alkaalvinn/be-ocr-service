import os
from app import app
from config import config

if __name__ == '__main__':
    # Get environment
    env = os.environ.get('FLASK_ENV', 'development')

    # Load configuration
    app.config.from_object(config[env])

    # Initialize app with config
    config[env].init_app(app)

    # Get host and port from environment or use defaults
    host = os.environ.get('HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', 5000))
    debug = app.config.get('DEBUG', False)

    print(f"Starting OCR Service in {env} mode...")
    print(f"Server running on http://{host}:{port}")
    print("API Endpoints:")
    print("  POST /ocr - Process single receipt")
    print("  POST /ocr/batch - Process multiple receipts")
    print("  GET  /health - Health check")

    app.run(host=host, port=port, debug=debug)