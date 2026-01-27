#!/usr/bin/env python3
"""
Legal Analysis Utilities - Tìm văn bản có rủi ro và mâu thuẫn
Gộp chức năng từ test_real_risk_detection.py và find_contradiction_docs.py
"""

import json
import re
from typing import List, Dict

def load_documents(data_file: str) -> List[Dict]:
    """Load documents từ file"""
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if isinstance(data, dict) and 'documents' in data:
        return data['documents']
    elif isinstance(data, list):
        return data
    else:
        print("Không thể parse cấu trúc dữ liệu")
        return []

def find_risk_documents(documents: List[Dict]) -> Dict:
    """Tìm văn bản có rủi ro kiện tụng và khó thi hành"""
    
    litigation_patterns = [
        r'kiện.*?tụng',
        r'tranh.*?chấp', 
        r'khiếu.*?nại',
        r'tố.*?cáo',
        r'vi phạm.*?quyền',
        r'thiệt hại.*?lợi ích',
        r'Bộ.*?luật.*?Tố.*?tụng',
        r'xử.*?lý.*?vi.*?phạm.*?hành.*?chính'
    ]
