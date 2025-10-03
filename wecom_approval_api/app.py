import os
import json
import glob
from flask import Flask, jsonify, request

app = Flask(__name__)
DATA_DIR = "data"

@app.route('/')
def index():
    """
    Provides basic information about the available API endpoints.
    """
    return jsonify({
        "message": "Welcome to the WeCom Approvals API",
        "endpoints": {
            "/api/approvals": "GET the latest daily approvals. Use ?date=YYYY-MM-DD to get data for a specific date."
        }
    })

@app.route('/api/approvals', methods=['GET'])
def get_approvals():
    """
    API endpoint to retrieve approval data.
    - If a 'date' query parameter (YYYY-MM-DD) is provided, it returns data for that specific date.
    - Otherwise, it returns the latest available approval data.
    """
    date_str = request.args.get('date')

    if not os.path.exists(DATA_DIR) or not os.listdir(DATA_DIR):
        return jsonify({"error": "No data available. The scheduler might not have run yet."}), 404

    if date_str:
        # Get data for a specific date
        file_path = os.path.join(DATA_DIR, f"approvals_{date_str}.json")
        if not os.path.exists(file_path):
            return jsonify({"error": f"No data found for date: {date_str}"}), 404
    else:
        # Get the latest data file
        try:
            list_of_files = glob.glob(os.path.join(DATA_DIR, 'approvals_*.json'))
            if not list_of_files:
                return jsonify({"error": "No approval data files found."}), 404
            file_path = max(list_of_files, key=os.path.getctime)
        except Exception as e:
            return jsonify({"error": "Could not determine the latest data file.", "details": str(e)}), 500

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify(data)
    except json.JSONDecodeError:
        return jsonify({"error": f"Could not decode JSON from file: {os.path.basename(file_path)}"}), 500
    except Exception as e:
        return jsonify({"error": "An unexpected error occurred while reading the data file.", "details": str(e)}), 500

if __name__ == '__main__':
    # Note: For production, use a proper WSGI server like Gunicorn or uWSGI.
    app.run(host='0.0.0.0', port=8080, debug=True)