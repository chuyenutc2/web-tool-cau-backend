# web-tool-cau/backend/app.py

from flask import Flask, request, send_file, jsonify
from flask_cors import CORS # Import thư viện CORS
import pandas as pd
import io

# Import hàm predict_ann từ file your_ann_module.py
from your_ann_module import predict_ann

app = Flask(__name__)

# Kích hoạt CORS cho ứng dụng Flask
# Điều này cho phép frontend (chạy trên localhost:3000) gửi yêu cầu đến backend (localhost:5000)
# LƯU Ý: Khi triển khai thực tế, bạn sẽ cần cấu hình origins chặt chẽ hơn
CORS(app, resources={r"/predict": {"origins": "http://localhost:3000"}})

@app.route("/")
def home():
    """Route mặc định để kiểm tra backend đã chạy chưa."""
    return "Backend của Web Tool tính tải trọng nhiệt dầm cầu đã sẵn sàng!"

@app.route("/predict", methods=["POST"])
def predict():
    """
    Route để xử lý việc tải lên file Excel, chạy ANN và trả về kết quả.
    """
    print("\n--- Yêu cầu POST nhận được tại /predict ---")

    # 1. Kiểm tra xem request có chứa file hay không
    if 'file' not in request.files:
        print("Lỗi: Không tìm thấy trường 'file' trong request.files")
        return jsonify({"error": "Không tìm thấy file nào được tải lên. Vui lòng chọn file."}), 400

    file = request.files['file']

    # 2. Kiểm tra tên file rỗng
    if file.filename == '':
        print("Lỗi: Tên file rỗng.")
        return jsonify({"error": "Tên file không hợp lệ. Vui lòng chọn một file hợp lệ."}), 400

    # 3. Kiểm tra định dạng file (chỉ chấp nhận .xlsx hoặc .xls)
    if not (file.filename.endswith('.xlsx') or file.filename.endswith('.xls')):
        print(f"Lỗi: Định dạng file không được hỗ trợ: {file.filename}")
        return jsonify({"error": "Chỉ chấp nhận file Excel (.xlsx hoặc .xls). Vui lòng tải lên đúng định dạng."}), 400

    try:
        # 4. Đọc file Excel bằng pandas
        # File Storage object (file) có thể được truyền trực tiếp cho pd.read_excel
        print(f"Đang đọc file Excel: {file.filename}")
        df_input = pd.read_excel(file)

        # 5. Kiểm tra DataFrame đầu vào có rỗng không
        if df_input.empty:
            print("Lỗi: File Excel rỗng hoặc không chứa dữ liệu hợp lệ.")
            return jsonify({"error": "File Excel rỗng hoặc không chứa dữ liệu nào. Vui lòng kiểm tra lại file của bạn."}), 400

        # 6. Gọi hàm predict_ann của bạn để xử lý dữ liệu
        print("Đang gọi hàm predict_ann để xử lý dữ liệu...")
        df_result = predict_ann(df_input)

        # 7. Kiểm tra DataFrame kết quả có rỗng không (trường hợp ANN trả về rỗng hoặc lỗi)
        if df_result.empty:
            print("Cảnh báo: Hàm predict_ann trả về DataFrame rỗng hoặc không có cột kết quả.")
            return jsonify({"error": "Mô hình ANN không tạo ra kết quả hợp lệ. Vui lòng kiểm tra lại logic mô hình của bạn và file đầu vào."}), 500

        # Thêm một kiểm tra nếu hàm predict_ann trả về lỗi dưới dạng DataFrame (như ví dụ)
        if "Error" in df_result.columns:
            print(f"Lỗi từ predict_ann: {df_result['Error'].iloc[0]}")
            return jsonify({"error": f"Lỗi xử lý mô hình: {df_result['Error'].iloc[0]}"}), 400


        # 8. Xuất DataFrame kết quả ra một buffer trong bộ nhớ (để gửi về frontend)
        output_buffer = io.BytesIO()
        # Không ghi index vào file Excel kết quả
        df_result.to_excel(output_buffer, index=False, sheet_name='KetQuaANN')
        output_buffer.seek(0) # Đưa con trỏ về đầu buffer để có thể đọc được

        # 9. Trả về file kết quả cho frontend
        print("Trả về file kết quả thành công!")
        return send_file(output_buffer,
                         download_name="ket_qua_tai_trong_nhiet.xlsx", # Tên file khi người dùng tải xuống
                         as_attachment=True, # Bắt buộc trình duyệt tải xuống thay vì hiển thị
                         mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet') # MIME type cho file .xlsx

    except Exception as e:
        # 10. Xử lý các lỗi ngoại lệ (ví dụ: lỗi khi đọc file, lỗi trong ANN)
        print(f"Lỗi xảy ra trong quá trình xử lý: {e}")
        return jsonify({"error": f"Đã xảy ra lỗi trong quá trình xử lý: {str(e)}. Vui lòng kiểm tra lại file Excel hoặc liên hệ hỗ trợ."}), 500

if __name__ == "__main__":
    # Chạy ứng dụng Flask ở chế độ debug (chỉ dùng khi phát triển nội bộ)
    # Debug mode sẽ tự động tải lại server khi bạn thay đổi code.
    # Chạy trên cổng 5000 (đây là cổng mặc định mà frontend sẽ gửi yêu cầu tới)
    app.run(debug=True, port=5000)