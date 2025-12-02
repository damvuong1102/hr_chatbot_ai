import pandas as pd
from sqlalchemy import create_engine
import re

# 1. KẾT NỐI
db_connection_str = 'mysql+pymysql://root:@localhost/hr_chatbot_db'
db_connection = create_engine(db_connection_str)

# 2. ĐỌC EXCEL
print("🚀 Đang đọc file Excel...")
df = pd.read_excel('nhan_su.xlsx', sheet_name=0)

# Dọn dẹp tên cột
print("🛠 Đang dọn dẹp tên cột...")
df.columns = df.columns.str.replace(r'\s+', ' ', regex=True).str.strip()

# 3. MAPPING (ĐÃ BỎ 4 CỘT THỪA: Team NS, Note NV mới, Phân quyền, Link ảnh)
rename_dict = {
    'Mã NV': 'ma_nv',
    'Họ và tên': 'ho_va_ten',
    'Khối': 'khoi_hanh_chinh',
    'Phòng ban': 'phong_ban',
    'Team': 'team', # Chỉ giữ team chữ
    
    # CÁC CỘT QUAN TRỌNG KHÁC
    'Chức vụ/ Chức vụ tương đương': 'chuc_vu',
    'Vị trí- chức danh- chức danh giao dịch': 'vi_tri_chuc_danh',
    
    'Ngày sinh': 'ngay_sinh',
    'Giới tính': 'gioi_tinh',
    'CMND/ CCCD/ HC': 'cmnd_cccd',
    'Ngày cấp': 'ngay_cap',
    'Nơi cấp': 'noi_cap',
    'Số điện thoại': 'sdt',
    'Email công ty': 'email_cong_ty',
    'Quản lý': 'quan_ly',
    'Duyệt đơn từ': 'duyet_don_tu',
    'Nơi làm việc': 'noi_lam_viec', 
    'VP làm việc': 'van_phong_lam_viec',
    'Ghi chú': 'ghi_chu'
}

# 4. ĐỔI TÊN VÀ LỌC
df_clean = df.rename(columns=rename_dict)

# Chỉ lấy cột có trong rename_dict (Tự động loại bỏ các cột không map)
final_cols = [col for col in rename_dict.values() if col in df_clean.columns]
df_final = df_clean[final_cols]

print(f"✅ Đã lọc còn {len(df_final.columns)} cột quan trọng.")

# 5. ĐẨY VÀO MYSQL
try:
    df_final.to_sql('nhan_vien', db_connection, if_exists='replace', index=False)
    print(f"💾 Đã lưu {len(df_final)} dòng vào MySQL.")
except Exception as e:
    print(f"❌ Lỗi Import: {e}")