import pandas as pd
from sqlalchemy import create_engine
from openai import OpenAI
from pinecone import Pinecone
import time
import unicodedata

# ======================================================
# 1. CẤU HÌNH HỆ THỐNG
# ======================================================
OPENAI_API_KEY = "sjtw9nukxDEvCu3iRfENuPoBdVg_lwzkVfMJl9QqJBUA"
PINECONE_API_KEY = "StraEMHbtfkBXYprooM1rGBn"
PINECONE_INDEX = "hr-chatbot-data"
# Lưu ý: Thêm charset=utf8mb4 để không bị lỗi font tiếng Việt khi đọc từ MySQL
DB_URL = 'mysql+pymysql://root:@localhost/hr_chatbot_db?charset=utf8mb4'

client = OpenAI(api_key=OPENAI_API_KEY)
pc = Pinecone(api_key=PINECONE_API_KEY)
db_engine = create_engine(DB_URL)

# ======================================================
# 2. DỮ LIỆU NGỮ NGHĨA (HARDCODED FULL)
# ======================================================

# --- A. DATA TỔ CHỨC (Mô tả Khối, Phòng, Team, Địa điểm) ---
ORG_DATA = [
  {
    "comment": "=== PHẦN 1: KHỐI (BUSINESS UNIT) ==="
  },
  {
    "type": "khoi",
    "name": "BGĐ Thường trực",
    "full_name": "Ban Giám Đốc Thường trực",
    "description": "Bộ phận lãnh đạo cấp cao nhất, đưa ra chiến lược và chỉ đạo hoạt động toàn tập đoàn.",
    "keywords": ["sếp tổng", "lãnh đạo", "chỉ đạo", "chiến lược", "họp giao ban"]
  },
  {
    "type": "khoi",
    "name": "BO",
    "full_name": "Back Office",
    "description": "Khối hỗ trợ vận hành (Văn phòng), bao gồm các chức năng: Hành chính, Nhân sự, Kế toán, Pháp chế, IT nội bộ.",
    "keywords": ["hành chính", "giấy tờ", "hỗ trợ", "lương", "nhân sự", "pháp lý"]
  },
  {
    "type": "khoi",
    "name": "Digital",
    "full_name": "Digital Media & Technology",
    "description": "Khối phát triển nền tảng số, mạng xã hội, ứng dụng và công nghệ.",
    "keywords": ["công nghệ", "mạng xã hội", "app", "web", "online", "kỹ thuật số"]
  },
  {
    "type": "khoi",
    "name": "Sản xuất",
    "full_name": "Production House",
    "description": "Khối chịu trách nhiệm sáng tạo và sản xuất nội dung (Show truyền hình, Video, Livestream).",
    "keywords": ["quay phim", "dựng phim", "content", "nội dung", "studio", "phim trường"]
  },
  {
    "comment": "=== PHẦN 2: PHÒNG BAN (DEPARTMENT) - GIẢI NGHĨA TỪ VIẾT TẮT ĐẶC THÙ ==="
  },
  {
    "type": "phong",
    "name": "NetDev",
    "full_name": "Network Development",
    "description": "Phòng phát triển mạng lưới đa kênh (MCN), quản lý các kênh YouTube/Facebook và Creator.",
    "keywords": ["mcn", "network", "youtube", "quản lý kênh", "tăng view"]
  },
  {
    "type": "phong",
    "name": "Shoppertainment",
    "full_name": "Shopping + Entertainment",
    "description": "Phòng kết hợp giữa giải trí và thương mại điện tử (Livestream bán hàng).",
    "keywords": ["livestream bán hàng", "thương mại điện tử", "tiktok shop", "bán hàng"]
  },
  {
    "type": "phong",
    "name": "Doctor Network",
    "full_name": "Doctor Network (Dự án/Công ty con)",
    "description": "Đơn vị phát triển mạng lưới y tế, bác sĩ và nội dung sức khỏe.",
    "keywords": ["sức khỏe", "y tế", "bác sĩ", "khám bệnh"]
  },
  {
    "type": "phong",
    "name": "S&E",
    "full_name": "Sports & Entertainment",
    "description": "Kinh doanh và phát triển đối tác mảng Thể thao và Giải trí.",
    "keywords": ["thể thao", "giải trí", "sự kiện thể thao"]
  },
  {
    "comment": "=== PHẦN 3: TEAM (CHI TIẾT) & MAPPING ĐỊA ĐIỂM ==="
  },
  {
    "type": "team",
    "name": "Quản lý NS HN",
    "full_name": "Quản lý Nhân sự Hà Nội",
    "description": "Team phụ trách tuyển dụng, C&B và quan hệ lao động tại chi nhánh Hà Nội.",
    "keywords": ["tuyển dụng hà nội", "lương hà nội", "hr hà nội"],
    "location_code": "HN"
  },
  {
    "type": "team",
    "name": "Quản lý NS HCM",
    "full_name": "Quản lý Nhân sự Hồ Chí Minh",
    "description": "Team phụ trách tuyển dụng, C&B và quan hệ lao động tại trụ sở Hồ Chí Minh.",
    "keywords": ["tuyển dụng hcm", "lương hcm", "hr hcm"],
    "location_code": "HCM"
  },
  {
    "type": "team",
    "name": "Kế toán QT",
    "full_name": "Kế toán Quản trị",
    "description": "Team chuyên phân tích số liệu tài chính phục vụ ra quyết định nội bộ (không phải kế toán thuế).",
    "keywords": ["báo cáo nội bộ", "phân tích tài chính", "chi phí", "dòng tiền"]
  },
  {
    "type": "team",
    "name": "Marketing (DN)",
    "full_name": "Marketing Doctor Network",
    "description": "Team Marketing chuyên trách cho dự án Doctor Network.",
    "keywords": ["marketing sức khỏe", "quảng cáo bác sĩ", "pr doctor network"]
  },
  {
    "type": "team",
    "name": "Sales & PNS",
    "full_name": "Sales & Partnership",
    "description": "Team Kinh doanh và Quan hệ đối tác (Tài trợ, hợp tác chiến lược).",
    "keywords": ["bán hàng", "tài trợ", "booking", "hợp đồng", "doanh số"]
  },
  {
    "type": "team",
    "name": "SX & PH PNS Báo Đài",
    "full_name": "Sản xuất & Phát hành - Partnership Báo Đài",
    "description": "Team sản xuất nội dung và phân phối lên các kênh báo chí, đài truyền hình đối tác.",
    "keywords": ["truyền hình", "báo chí", "phát sóng", "hợp tác đài"]
  },
  {
    "type": "team",
    "name": "Team Content Category - Love",
    "description": "Team sản xuất chuyên sâu các nội dung về Tình yêu, Hẹn hò (VD: Bạn Muốn Hẹn Hò).",
    "keywords": ["hẹn hò", "tình yêu", "ghép đôi", "dating", "love"]
  },
  {
    "type": "team",
    "name": "Team Content Category - Family",
    "description": "Team sản xuất chuyên sâu các nội dung về Gia đình (VD: Vợ Chồng Son, Mẹ Chồng Nàng Dâu).",
    "keywords": ["gia đình", "vợ chồng", "mẹ chồng", "nuôi dạy con"]
  },
  {
    "type": "team",
    "name": "R&D",
    "full_name": "Research and Development",
    "description": "Nghiên cứu và phát triển các format chương trình mới hoặc công nghệ mới.",
    "keywords": ["nghiên cứu", "phát triển", "format mới", "sáng tạo"]
  },
  {
    "type": "team",
    "name": "Hành chính HN",
    "full_name": "Hành chính Hà Nội",
    "description": "Team quản lý văn phòng phẩm, cơ sở vật chất tại văn phòng Hà Nội.",
    "location_code": "HN"
  },
  {
    "type": "team",
    "name": "Hành chính HCM",
    "full_name": "Hành chính Hồ Chí Minh",
    "description": "Team quản lý văn phòng phẩm, cơ sở vật chất tại văn phòng Hồ Chí Minh.",
    "location_code": "HCM"
  },
  {
    "comment": "=== PHẦN 4: ĐỊA ĐIỂM (LOCATION MAPPING) ==="
  },
  {
    "type": "location",
    "name": "MCV Complex (Q7, HCM)",
    "address": "Lô B7, Đường 19A, KCX Tân Thuận, Phường Tân Thuận Đông, Quận 7, TP. HCM",
    "short_code": "HCM",
    "description": "Trụ sở chính (Headquarter), nơi tập trung khối Sản xuất, Studio và BO."
  },
  {
    "type": "location",
    "name": "187 Nguyễn Lương Bằng (Hà Nội)",
    "address": "Tầng văn phòng F3, Tòa nhà 187 Nguyễn Lương Bằng, Phường Quang Trung, Quận Đống Đa, TP. Hà Nội",
    "short_code": "HN",
    "description": "Văn phòng chi nhánh Hà Nội."
  },
  {
    "type": "location",
    "name": "140/1 Lý Chính Thắng (Q3, HCM)",
    "address": "VP 302, Số 140/1 Lý Chính Thắng, Phường Võ Thị Sáu, Quận 3, TP. HCM",
    "short_code": "HCM",
    "description": "Văn phòng vệ tinh tại trung tâm thành phố."
  }
]

# --- B. DATA NHÓM CHỨC DANH (Phân loại công việc) ---
ROLE_DATA = {
  "metadata": {
    "project": "HR Data Standardization",
    "version": "1.0",
    "author": "HR Data Specialist"
  },
  "part_A_title_grouping": {
    "strategy": "Keyword-based Classification (Ưu tiên từ khóa dài trước)",
    "groups": [
      {
        "standard_group": "Board of Management (BOM)",
        "description": "Ban lãnh đạo cấp cao và Cố vấn.",
        "keywords": [
          "Tổng Giám đốc", "CEO", "Founder", "Co-Founder", 
          "Giám đốc điều hành", "Cố vấn", "Advisor", "Chủ tịch"
        ]
      },
      {
        "standard_group": "Sales & Account Management",
        "description": "Phụ trách doanh thu, quan hệ khách hàng và đối ngoại.",
        "keywords": [
          "Account", "Sales", "Kinh doanh", "Business Development", 
          "BD", "CS", "Customer Service", "Partnership", "Đối ngoại"
        ]
      },
      {
        "standard_group": "Technology & Product",
        "description": "Nhóm kỹ thuật, phát triển sản phẩm và hạ tầng CNTT.",
        "keywords": [
          "Developer", "Engineer", "Lập trình", "IT", "Helpdesk", 
          "System", "Product Owner", "Product Manager", "Tester", "QA/QC", "Tech Lead"
        ]
      },
      {
        "standard_group": "Content & Creative",
        "description": "Sản xuất nội dung, hình ảnh, video.",
        "keywords": [
          "Editor", "Biên tập", "Content", "Writer", "Copywriter",
          "Designer", "Thiết kế", "Artist", "Producer", 
          "Dựng phim", "Quay phim", "Cameraman", "Video", "Creative"
        ]
      },
      {
        "standard_group": "Operations & General Affairs",
        "description": "Vận hành văn phòng, kho bãi, an ninh.",
        "keywords": [
          "Lái xe", "Driver", "Bảo vệ", "Security", "Thủ kho", 
          "Warehouse", "Tạp vụ", "Hành chính", "Admin", "Receptionist", "Lễ tân"
        ]
      },
      {
        "standard_group": "Back Office (HR/Finance/Legal)",
        "description": "Khối hỗ trợ: Nhân sự, Kế toán, Pháp chế.",
        "keywords": [
          "HR", "Nhân sự", "Tuyển dụng", "C&B", "L&D",
          "Kế toán", "Accountant", "Finance", "Tài chính", "Thu ngân",
          "Legal", "Pháp chế", "Luật sư"
        ]
      }
    ],
    "fallback_group": "Other / Unclassified"
  },
  "part_B_manager_name_cleaning": {
    "step_1_alias_mapping": {
      "description": "Thay thế các cụm từ viết tắt hoặc tên gọi thân mật thành tên đầy đủ có trong DB nhân sự trước khi tách.",
      "mapping_dictionary": {
        "BGĐ (Anh Liêm - Chị Thanh Thủy)": "Phạm Từ Liêm/Nguyễn Thị Thanh Thủy",
        "Anh Liêm": "Phạm Từ Liêm",
        "Chị Thanh Thủy": "Nguyễn Thị Thanh Thủy",
        "Chị Thủy": "Nguyễn Thị Thanh Thủy",
        "Chị Hằng Nga": "Nguyễn Thị Hằng Nga",
        "Anh Tuấn": "Bùi Anh Tuấn"
      }
    },
    "step_2_splitting_rules": {
      "description": "Quy tắc tách chuỗi thành danh sách (List) dựa trên các ký tự phân cách hỗn loạn.",
      "regex_pattern": "[\\/\\,\\&\\-]|(\\s+và\\s+)|(\\s+-\\s+)",
      "python_logic_pseudocode": "re.split(r'[\\/\\,\\&]|\\s\\-\\s', normalized_string)"
    },
    "step_3_normalization": {
      "description": "Làm sạch từng tên sau khi tách.",
      "actions": [
        "Trim whitespace (xóa khoảng trắng thừa đầu cuối)",
        "Remove Title Prefixes (Xóa: Mr, Ms, Anh, Chị, Ông, Bà nếu còn sót)",
        "Capitalize Words (Viết hoa chữ cái đầu mỗi từ)"
      ],
      "remove_prefixes_regex": "^(Mr\\.|Ms\\.|Anh|Chị|Ông|Bà)\\s+"
    }
  },
  "example_output_transformation": [
    {
      "input_raw": "BGĐ (Anh Liêm - Chị Thanh Thủy)",
      "process": "Alias Map -> 'Phạm Từ Liêm/Nguyễn Thị Thanh Thủy' -> Split('/')",
      "output_final": ["Phạm Từ Liêm", "Nguyễn Thị Thanh Thủy"]
    },
    {
      "input_raw": "Trần Thị Thu Hà, Vũ Thị Khánh Linh",
      "process": "Split(',') -> Trim",
      "output_final": ["Trần Thị Thu Hà", "Vũ Thị Khánh Linh"]
    },
    {
      "input_raw": "Phạm Từ Liêm/Bùi Anh Tuấn",
      "process": "Split('/') -> Trim",
      "output_final": ["Phạm Từ Liêm", "Bùi Anh Tuấn"]
    }
  ]
}

# Tạo Map tra cứu nhanh cho ORG_DATA
ORG_DICT = {
    item['name'].lower(): item['description'] 
    for item in ORG_DATA 
    if 'name' in item  
}

def get_role_description(title):
    """Tìm mô tả chức danh dựa trên cấu trúc ROLE_DATA mới"""
    title_lower = str(title).lower()
    
    # 1. Trích xuất danh sách groups từ cấu trúc lồng nhau
    # Truy cập vào: part_A_title_grouping -> groups
    groups = ROLE_DATA.get('part_A_title_grouping', {}).get('groups', [])

    for group in groups:
        # 2. Duyệt qua keywords
        for kw in group.get('keywords', []):
            if kw.lower() in title_lower:
                # 3. Lấy tên nhóm (Key trong data của bạn là 'standard_group')
                g_name = group.get('standard_group', 'Unknown Group')
                desc = group.get('description', '')
                return f"Thuộc nhóm '{g_name}': {desc}"
    return ""

# ======================================================
# 3. CÁC HÀM XỬ LÝ TEXT
# ======================================================
def normalize_text(text):
    """Làm sạch văn bản, xử lý Null"""
    if pd.isna(text) or str(text).lower() in ['nan', 'none', '', 'null']: 
        return "Không có thông tin"
    return str(text).strip()

def make_safe_id(text):
    """Tạo ID an toàn cho Pinecone (ASCII only, thay khoảng trắng bằng _)"""
    text = unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode('utf-8')
    return text.strip().replace(" ", "_")

# ======================================================
# 4. CHƯƠNG TRÌNH CHÍNH (MAIN)
# ======================================================
def main():
    print("🔄 [1/4] Đang lấy dữ liệu từ MySQL...")
    try:
        # Lấy dữ liệu từ bảng nhan_vien
        df = pd.read_sql("SELECT * FROM nhan_vien", db_engine)
        print(f"   -> Đã tải thành công {len(df)} dòng nhân viên.")
    except Exception as e:
        print(f"❌ Lỗi kết nối DB: {e}")
        return
    print("🔄 Đang xây dựng bản đồ quan hệ Sếp - Nhân viên...")
    
    # Dictionary quản lý
    MANAGER_MAP = {'Phạm Từ Liêm': ['Nguyễn Thị Hằng Nga', 'Nguyễn Thị Thanh Thủy', 'Phạm Thị Thu Hường', 'Đỗ Thị Duyên', 'Nguyễn Thị Duyên', 'Lâm Đặng Bích Thủy', 'Phạm Quốc Bảo', 'Bùi Anh Tuấn', 'Nguyễn Thanh Bình', 'Đàm Thị Thu Hiền', 'Đặng Thị Hà', 'Huỳnh Hải Huỳnh', 'Nguyễn Thị Vân Khánh', 'YuYa Okamoto', 'Đỗ Duy Anh'],
    'Nguyễn Thị Thanh Thủy': ['Nguyễn Ngọc Thanh Diệu', 'Huỳnh Thị Kim Ngân', 'Bùi Anh Tuấn', 'Nguyễn Văn Ra Riêm', 'Nguyễn Văn Chương', 'Phan Thanh Hiền', 'Trần Mạnh Trí', 'Đặng Mỹ Duyên', 'Lại Nguyễn Sơn Tâm', 'Nguyễn Mai Thanh Phương', 'Lê Thị Thủy Tiên', 'Huỳnh Lê Hạnh Dung', 'Phạm Phương Thảo', 'Nguyễn Thị Hồng Hạnh', 'Lê Kim Chi', 'Nguyễn Thị Tuyết Anh', 'Lê Thị Giang', 'Lê Thị Mộng Tuyền', 'Nguyễn Thị Thảo Nhi'],
    'Nguyễn Thị Hằng Nga': ['Bùi Anh Tuấn', 'Nguyễn Văn Ra Riêm', 'Nguyễn Văn Chương', 'Nguyễn Thị Thanh Thúy', 'Ngô Hương Anh', 'Nguyễn Phước Cẩm Viên', 'Trần Thụy Thy Phúc', 'Lê Phi Long', 'Trần Thị Minh Huyền', 'Đặng Thị Huệ'],
    'Phan Thanh Hiền': ['Nguyễn Giao Huyên', 'Hoàng Thị Lan', 'Phan Trường Giang'],
    'Bùi Anh Tuấn': ['Nguyễn Văn Ra Riêm', 'Nguyễn Văn Chương', 'Nguyễn Thanh Bình', 'Đường Tài Phú'],
    'Đàm Thị Thu Hiền': ['Phạm Thị Vân', 'Lưu Thị Hồng Nhung', 'Bùi Thị Phương Thảo', 'Huỳnh Lê Thiên Phương', 'Lưu Văn Thái', 'Trần Quốc Thừa', 'Ngô Thị Yến', 'Hồng Thị Hải Vân', 'Trần Quan Bình', 'Nguyễn Văn Út', 'Trương Thị Hiệp', 'Nguyễn Thị Thanh Tuyền', 'Trần Thị Khánh Linh', 'Bùi Ngọc Tuyền'],
    'Đặng Thị Hà': ['Nguyễn Thị Ngọc Tiên', 'Hồ Thị Việt Hằng', 'Hoàng Thị Phương Lan', 'Huỳnh Thị Bích Phượng', 'Lưu Thị Minh Thư', 'Nguyễn Thị Phương Thảo', 'Trần Trung Chánh', 'Nguyễn Hoàng Mai Anh', 'Đặng Thị Út Pha', 'Phan Thiên Trí', 'Nguyễn Trần Hạnh Minh'],
    'Phạm Thị Thu Hường': ['Phan Thị Bình Nghĩa', 'Bùi Thị Phương Mai', 'Vũ Hoàng Hằng', 'Phạm Thanh Dung', 'Đặng Thị Thu Anh', 'Nguyễn Ngọc Yến', 'Trần Thị Hồng Trang', 'Kiều Thúy Quỳnh', 'Phương Thu Hương', 'Nguyễn Thị Hạnh', 'Đỗ Ngọc Lan Trinh', 'Phan Thị Thu Trang', 'Đinh Nhật Lệ', 'Hoàng Thị Hà Linh', 'Nguyễn Thị Lan Anh', 'Trần Bảo Ngọc', 'Trịnh Thị Kim Chi', 'Trần Thị Thu Huyền', 'Trần Thị Thùy Trang', 'Hoàng Minh Khánh', 'Thiều Kim Cường', 'Nguyễn Tuấn Anh', 'Bùi Ngọc Lân'],
    'Phan Thị Bình Nghĩa': ['Vũ Thị Khánh Huyền', 'Lưu Thị Thảo', 'Võ Trần Phương Thảo'],
    'Huỳnh Hải Huỳnh': ['Nguyễn Quốc Toàn', 'Trần Thanh Phương', 'Bùi Thanh Thoại', 'Trần Mạnh Trí', 'Trịnh Ngọc Minh', 'Vũ Trương Tấn Đạt'],
    'Đặng Mỹ Duyên': ['Phan Nguyễn Quốc Khánh', 'Nguyễn Văn Phát', 'Tăng Lê Nhã Hân', 'Nguyễn Minh Hiếu', 'Võ Ngọc Quí'],
    'Nguyễn Thị Vân Khánh': ['Tăng Lê Nhã Hân', 'Lê Vân Anh', 'Hà Huy Hưởng'],
    'BGĐ (Anh Liêm - Chị Thanh Thủy)': ['Lê Thị Bảo Ngọc'],
    'Lại Nguyễn Sơn Tâm': ['Võ Thị Huỳnh Anh', 'Nguyễn Ngọc Mỹ Bình'],
    'Lâm Đặng Bích Thủy': ['Dương Ngọc Kim', 'Vũ Thị Thương Thảo', 'Nguyễn Thị Thu Lài', 'Đường Tài Phú'],
    'Huỳnh Lê Hạnh Dung': ['Nguyễn Như Quỳnh (PR)', 'Lương Bảo Hân', 'Nguyễn Cao Ngọc Châu'],
    'Nguyễn Thị Hồng Hạnh': ['Trần Thu Thảo', 'Nguyễn Việt Phương'],
    'BGĐ SX (Anh Liêm - Nga - Thủy)': ['Vũ Thị Ngọc Thu', 'Phạm Văn Điều'],
    'Lê Kim Chi': ['Võ Trần Thành Đạt', 'Trần Thị Thùy An', 'Phạm Thùy Vân Anh', 'Bùi Cao Yến Diễm', 'Lại Hằng Phương Thư', 'Đỗ Trần Tuệ Anh', 'Nghiêm Vương Mạnh', 'Đỗ Thị Cẩm Hương', 'Nguyễn Trần Minh Quân', 'Nguyễn Hải Anh Tuấn'],
    'Đỗ Thị Duyên': ['Tống Như Quỳnh', 'Cao Thị Lan Hương', 'Nguyễn Thị Kiều Oanh', 'Trần Gia Minh Thi', 'Nguyễn Phương Bình', 'Trần Thị Thu Hà', 'Đỗ Thị Thu Hiền', 'Phạm Thị Thương', 'Nguyễn Thy Thy', 'Nguyễn Thị Kim Loan', 'Giang Đĩnh Ánh', 'Nguyễn Trần Nhật Đăng', 'Tống Thị Phương Thu', 'Nguyễn Tiến Dũng', 'Mai Bá Chiến', 'Chiêm Quỳnh Phong Phương/ Chiêm Ngọc Quỳnh', 'Dư Kim Bửu', 'Vũ Thị Ngọc', 'Võ Minh Nghĩa', 'Vũ Thị Hằng', 'Nguyễn Trọng Nhân', 'Đoàn Văn Thắng', 'Nguyễn Anh Tuấn', 'Lê Ngọc Tường Vy'],
    'Tống Như Quỳnh': ['Nguyễn Mai Hạnh Vy', 'Đỗ Hoàng Yến Nhi', 'Đỗ Nguyễn Phương Uyên'],
    'Cao Thị Lan Hương': ['Bùi Thị Thanh Tâm', 'Nguyễn Chí Trung', 'Nguyễn Huỳnh Nhật Vy', 'Nguyễn Mộng Giao', 'Nguyễn Thị Huyền Trâm', 'Nguyễn Chí Nhân', 'Phan Hoàng Ngọc Châu', 'Trần Quốc Duy', 'Trần Thị Diệu Linh', 'Trương Thị Yến Khoa', 'Võ Yến Nhi'],
    'Nguyễn Thị Kiều Oanh': ['Lương Nguyễn Xuân An', 'Tăng Tiểu Mẫn', 'Chu Thị Quỳnh Như', 'Nguyễn Phúc Đạt Huy', 'Nguyễn Ngọc Phụng', 'Nguyễn Thị Trâm Ngọc', 'Lương Hàng Nguyên Tâm', 'Trần Tô Phương Vy', 'Nguyễn Phạm Phương Anh'],
    'Trần Gia Minh Thi': ['Nguyễn Hoàng Hoa Thi', 'Văn Thị Minh Trang'],
    'Nguyễn Phương Bình': ['Huỳnh Thiên Nhi', 'Nguyễn Lê Thiên Ngân', 'Trịnh Tấn Minh', 'Nguyễn Đức Thịnh', 'Lương Thành Trí', 'Lương Huỳnh Quỳnh Hương'],
    'Trần Thị Thu Hà': ['Nguyễn Ngọc Hân', 'Lê Thị Hải Anh', 'Đoàn Việt Hà', 'Phạm Ngọc Mai', 'Đặng Công Thành', 'Chu Thị Thoa', 'Hoàng Nguyễn Ngọc Liễu', 'Lê Minh Tấn', 'Giáp Thị Lan Anh', 'Vũ Thị Khánh Linh', 'Nguyễn Văn Đồng', 'Nguyễn Lương Mạnh', 'Lê Văn Tỉnh', 'Nguyễn Thị Luân', 'Phạm Thị Liễu', 'Nguyễn Thị Tuyết Lan', 'Diệp Tú Phương', 'Đoàn Nhật Đang', 'Tạ Thị Thủy Tiên', 'Đoàn Nguyễn Khả Hân', 'Nguyễn Như Quỳnh', 'Hà Thị Mai', 'Nguyễn Thị Anh Thư', 'Nguyễn Thị Bích Hằng', 'Nguyễn Thị Khánh Linh', 'Đinh Tiến Anh', 'Nguyễn Văn Việt', 'Lương Hoàng Cẩm Tú', 'Văn Thị Lệ Ngân', 'Dương Diệu My', 'Bùi Hà Trang', 'Giả Trương Ngọc Quỳnh', 'Bùi Thanh Trà', 'Nguyễn Khánh Linh', 'Trần Thị Ngọc Bích', 'Nguyễn Thị Mỹ Phương'],
    'Vũ Thị Khánh Linh': ['Nguyễn Ngọc Hân', 'Phạm Ngọc Mai', 'Nguyễn Lương Mạnh', 'Nguyễn Thị Bích Hằng', 'Lương Hoàng Cẩm Tú', 'Nguyễn Khánh Linh'],
    'Lê Minh Tấn': ['Lê Thị Hải Anh', 'Nguyễn Thị Tuyết Lan', 'Diệp Tú Phương', 'Đoàn Nhật Đang', 'Đoàn Nguyễn Khả Hân', 'Nguyễn Như Quỳnh', 'Nguyễn Thị Anh Thư', 'Nguyễn Thị Mỹ Phương'],
    'Nguyễn Thị Luân': ['Đoàn Việt Hà', 'Giáp Thị Lan Anh', 'Phạm Thị Liễu', 'Hà Thị Mai', 'Văn Thị Lệ Ngân'],
    'Đặng Công Thành': ['Chu Thị Thoa', 'Hoàng Nguyễn Ngọc Liễu', 'Tạ Thị Thủy Tiên', 'Nguyễn Thị Khánh Linh', 'Nguyễn Văn Việt', 'Trần Thị Ngọc Bích'],
    'Nguyễn Văn Đồng': ['Lê Văn Tỉnh'],
    'Đỗ Thị Thu Hiền': ['Trần Hoàng Anh Thư', 'Nguyễn An Thương', 'Trần Quỳnh Mơ', 'Huỳnh Nguyễn Mỹ Duyên', 'Phan Lê Thu Nhàn', 'Nguyễn Thị Ngọc Minh', 'Huỳnh Hà Trâm', 'Dương Tiểu Duyên', 'Võ Minh Đức Thịnh'],
    'Nguyễn Thy Thy': ['Nguyễn Thị Minh Thư', 'Nguyễn Đồng Song Đăng', 'Thái Thụy Hạnh Nguyên', 'Nguyễn Cao Hoàng Lợi', 'Nguyễn Duy Phúc'],
    'Nguyễn Thị Kim Loan': ['Trần Hữu Huy', 'Phạm Trần Tú Uyên', 'Nguyễn Yến Nhi', 'Phạm Dương Quí', 'Huỳnh Đoàn Minh Thư', 'Dương Lê Hồng Hiếu', 'Nguyễn Bích Tuyền', 'Nguyễn Nhã Yên', 'Nguyễn Phạm Tuyết Anh', 'Bùi Huyền Tuyết Ngọc', 'Hồ Đình Lực'],
    'Giang Đĩnh Ánh': ['Lê Minh Triết', 'Trần Minh Chiến', 'Võ Thị Thúy Quỳnh', 'Nguyễn Ngọc Thảo Ly', 'Cao Thị Ngọc Hân', 'Phó Hải Nguyên', 'Lý Trúc Ngân', 'Nguyễn Đỗ Minh Anh', 'Phạm Thị Ngọc Vy', 'Nguyễn Yến Vy'],
    'Nguyễn Trần Nhật Đăng': ['Nguyễn Nhã Thy', 'Nguyễn Xuân Tuấn Anh', 'Võ Thiên Thảo Nguyên', 'Đinh Đức Nguyên', 'Lê Huỳnh Cẩm Thy', 'Đỗ Đức Lượng'],
    'Tống Thị Phương Thu': ['Phạm Nguyễn Anh Thy', 'Hoàng Thị Thanh Chung', 'Trần Thị Kim Ngân', 'Lê Đình Đức', 'Cao Thị Mộng Kiều', 'Lê Võ Sông Hương', 'Võ Xuân Lê', 'Nguyễn Thị My Ny', 'Huỳnh Thị Xuân Trúc', 'Trần Thị Anh Thư', 'Phạm Thị Ngọc Linh', 'Lê Nguyễn Anh Thư'],
    'Phạm Nguyễn Anh Thy': ['Phạm Võ Việt Đoan', 'Nguyễn Cao Loan Anh'],
    'Hoàng Thị Thanh Chung': ['Nguyễn Trọng Phúc', 'Trịnh Văn Chiến', 'Nguyễn Thị Thanh Trúc (PNS)', 'Bùi Thị Tuyết Trinh'],
    'Nguyễn Thị Thu Lài': ['Phạm Thị Ngọc Thanh'],
    'Bùi Hồng Thái': ['Phạm Minh Thanh', 'Võ Nguyễn Ngọc Duy', 'Lạc Long Thanh', 'Nhữ Xuân Hải', 'Nguyễn Hồng Hậu', 'Trần Thị Bình'],
    'BGĐ SX (Nga - Thủy)': ['Bùi Hồng Thái', 'Phạm Tùng Lâm', 'Đào Thị Tuyết Nhung', 'Trần Phúc Đan Quyên', 'Trần Thị Anh', 'Lê Võ Anh Nhi', 'Nguyễn Phi Học Nguyên', 'Nguyễn Thăng Long'],
    'Nguyễn Thị Thanh Thúy': ['Trang Thị Thúy', 'Lâm Đặng Quốc Ân', 'Đặng Văn Giáo', 'Nguyễn Trung Hiếu', 'Lê Đức Việt', 'Trần Thanh Tùng'],
    'Phạm Văn Điều': ['Nguyễn Tấn Lộc', 'Nguyễn Trần Minh Nguyệt', 'Nguyễn Đức Quang'],
    'Đào Thị Tuyết Nhung': ['Võ Trần Nguyệt Trân', 'Cao Khánh Linh', 'Trần Ngọc Uyển Nhi', 'Nguyễn Thị Thanh Trúc', 'Nguyễn Thị Thùy', 'Tô Thị Thảo Nhi', 'Phan Quỳnh Nhã Thư', 'Phạm Hữu Ân'],
    'Trần Phúc Đan Quyên': ['Nguyễn Hoàng Anh', 'Nguyễn Lê Thu Thảo (Sản xuất)', 'Mai Thị Thu Thảo', 'Trần Thị Thúy Hường', 'Phạm Thụy Vân Anh', 'Nguyễn Mai Thanh', 'Lê Hoàng Phương Uyên'],
    'Trần Thị Anh': ['Hồ Sĩ Tèo', 'Ngô Minh Nhi', 'Võ Đặng Uyên Uyên'],
    'Lê Võ Anh Nhi': ['Ngô Thị Thảo Vy', 'Trần Hà Mai Hương', 'Phan Thị Thúy Hằng'],
    'Nguyễn Minh Hằng': ['Vương Phương Thảo'],
    'Nguyễn Phi Học Nguyên': ['Nguyễn Ngọc Đán', 'Nguyễn Ngọc Đại', 'Vũ Thị Mai Hương', 'Nguyễn Văn Vũ', 'Nguyễn Phan Kiều My', 'Lê Nhân', 'Lưu Khắc Đạt', 'Nguyễn Minh Nhật', 'Nguyễn Võ Vương Nhi', 'Bùi Thanh Duy', 'Hồ Văn Diện', 'Nguyễn Minh Hiếu (SX)', 'Vũ Quý Hiệp'],
    'Ban Giám đốc': ['Yuta Takada', 'Phạm Ngọc Duy Liêm', 'Phạm Thái Hòa', 'Phạm Thu Hằng'],
    'Yuya Okamoto': ['Hà Thị Quỳnh Lê', 'Trương Hoàng Yến', 'Trần Thanh Nhật', 'Nguyễn Thúy Vinh', 'Nguyễn Phúc Quỳnh Anh', 'Lê Thị Thu Ngân', 'Võ Thị Lan Phương', 'Nguyễn Thị Lan Anh (Mar)', 'Trần Quang Đạt', 'Nguyễn Thị Khánh Ly', 'Nguyễn Bảo Trung', 'Bùi Trần Thanh Vân', 'Trần Thị Bích Tiên'],
    'Phạm Quốc Bảo': ['Phạm Thị Ngọc Khánh'],
    'Nguyễn Thị Như Hảo': ['Nguyễn Cát Quỳnh'],
    'Hồ Thị Minh Hiếu': ['Nguyễn Thị Mai', 'Nguyễn Thị Lan Hương', 'Chu Thị Tuyết', 'Nguyễn Văn Công', 'Đinh Thị Hương', 'Nguyễn Lan Anh'],
    'Bùi Thanh Trà': ['Lê Duy Khánh'],
    'Nguyễn Thăng Long': ['Trương Bích Trân', 'Đặng Văn Cần', 'Nguyễn Bá Thẳng'],
    'Đỗ Thị Cẩm Hương': ['Trương Tuyết Ngọc'],}
    
    for _, row in df.iterrows():
        # Lấy tên nhân viên và tên sếp của họ
        nv_name = normalize_text(row.get('ho_va_ten'))
        sep_name = normalize_text(row.get('quan_ly'))
        
        # Nếu dòng này có ghi tên sếp
        if len(sep_name) > 2 and "không có" not in sep_name.lower():
            # Xử lý trường hợp 1 người có nhiều sếp (VD: A/B)
            # Tách ra để gán cho đúng từng người
            list_sep = [s.strip() for s in sep_name.replace("/", ",").split(",")]
            
            for s in list_sep:
                # Nếu sếp chưa có trong danh sách, tạo list mới
                if s not in MANAGER_MAP:
                    MANAGER_MAP[s] = []
                # Thêm nhân viên này vào danh sách đệ tử của sếp
                MANAGER_MAP[s].append(nv_name)  

    # Kết nối Pinecone
    print("🔄 [2/4] Đang kết nối Pinecone...")
    index = pc.Index(PINECONE_INDEX)
    
    # Xóa dữ liệu cũ (Reset Index để đảm bảo sạch sẽ)
    try:
        index.delete(delete_all=True)
        print("   -> Đã xóa sạch dữ liệu cũ (Clean Start).")
        time.sleep(2) # Đợi server xử lý lệnh xóa
    except: 
        print("   -> Index mới hoặc chưa có dữ liệu cũ.")
        pass

    print("🔄 [3/4] Đang Vector hóa (Embedding) & Upload...")
    vectors = []
    
    for i, row in df.iterrows():
        try:
            # --- A. LẤY DỮ LIỆU GỐC ---
            ma_nv = normalize_text(row.get('ma_nv'))
            ho_ten = normalize_text(row.get('ho_va_ten'))
            team = normalize_text(row.get('team'))
            khoi = normalize_text(row.get('khoi_hanh_chinh'))
            chuc_vu = normalize_text(row.get('chuc_vu'))
            vi_tri = normalize_text(row.get('vi_tri_chuc_danh'))
            quan_ly = normalize_text(row.get('quan_ly'))
            email = normalize_text(row.get('email_cong_ty'))
            sdt = normalize_text(row.get('sdt'))
            noi_lam_viec = normalize_text(row.get('noi_lam_viec'))
            van_phong = normalize_text(row.get('van_phong_lam_viec'))
            ghi_chu = normalize_text(row.get('ghi_chu'))
            phong_ban = normalize_text(row.get('phong_ban'))
            list_de_tu = MANAGER_MAP.get(ho_ten, [])

            info_quan_ly_text = ""
            if list_de_tu:
                # Nếu có tạo một câu văn mô tả
                # VD: "Ngoài ra, Phạm Từ Liêm đang trực tiếp quản lý các nhân sự: Nguyễn Văn A, Trần Thị B."
                ds_str = ", ".join(list_de_tu)
                info_quan_ly_text = f"\n- TRÁCH NHIỆM QUẢN LÝ: Đang trực tiếp quản lý {len(list_de_tu)} nhân sự, bao gồm: {ds_str}."
            
            # --- B. LÀM GIÀU NGỮ NGHĨA (FULL ENRICHMENT) ---
            # 1. Tra cứu mô tả Team/Khối từ ORG_DICT
            desc_team = ORG_DICT.get(team.lower(), "")
            desc_khoi = ORG_DICT.get(khoi.lower(), "")
            
            # 2. Tra cứu mô tả Nhóm chức danh từ ROLE_GROUPS
            desc_role = get_role_description(vi_tri)
            
            # --- C. TẠO TEXT CHUNK (NỘI DUNG MÀ BOT SẼ ĐỌC) ---
            # Sắp xếp lại câu văn cho tự nhiên để GPT dễ hiểu ngữ cảnh
            text_content = (
                f"Hồ sơ nhân sự: {ho_ten} (Mã NV: {ma_nv}).\n"
                f"- Chức danh: {vi_tri} (Cấp bậc: {chuc_vu}).\n"
                f"  {f'-> {desc_role}' if desc_role else ''}\n"  # Thêm mô tả nhóm công việc
                f"{info_quan_ly_text}\n"
                f"- Đơn vị công tác:\n"
                f"  + Team: {team}. {f'(Mô tả: {desc_team})' if desc_team else ''}\n"
                f"  + Phòng ban: {phong_ban}.\n"
                f"  + Khối: {khoi}. {f'(Mô tả: {desc_khoi})' if desc_khoi else ''}\n"
                f"- Quản lý trực tiếp (Reports to): {quan_ly}.\n"
                f"- Thông tin liên hệ: Email {email}, SĐT {sdt}.\n"
                f"- Địa điểm làm việc: {noi_lam_viec} ({van_phong}).\n"
                f"- Ghi chú bổ sung: {ghi_chu}."
            )
            
            # --- D. EMBEDDING (GỌI OPENAI) ---
            res = client.embeddings.create(input=text_content, model="text-embedding-3-small")
            
            # --- E. METADATA (DỮ LIỆU KÈM THEO ĐỂ LỌC SAU NÀY NẾU CẦN) ---
            metadata = {
                "text": text_content,
                "ma_nv": ma_nv,
                "team": team,
                "ho_ten": ho_ten,
                "van_phong": van_phong
            }
            
            # Tạo ID vector duy nhất
            vector_id = f"{make_safe_id(ma_nv)}_{i}"
            
            vectors.append((vector_id, res.data[0].embedding, metadata))
            
            # Upload theo batch (50 dòng/lần để tránh lỗi mạng và tối ưu tốc độ)
            if len(vectors) >= 50:
                index.upsert(vectors=vectors)
                print(f"   -> Đã nạp xong {i+1} hồ sơ...")
                vectors = []
                # Nghỉ xíu để tránh Rate Limit của OpenAI
                time.sleep(0.2)

        except Exception as e:
            print(f"⚠️ Lỗi xử lý dòng {i} ({row.get('ho_va_ten', 'Unknown')}): {e}")

    # Upload nốt phần còn lại (nếu có)
    if vectors: 
        index.upsert(vectors=vectors)
        print(f"   -> Đã nạp nốt {len(vectors)} hồ sơ cuối cùng.")
    
    print("✅ [4/4] HOÀN TẤT TOÀN BỘ QUÁ TRÌNH! (Ready for Semantic RAG)")

if __name__ == "__main__":
    main()