#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LEGAL RISK ANALYZER - YÊU CẦU 4
============================================================================
Phân tích rủi ro pháp lý từ văn bản luật Việt Nam
Tích hợp với kết quả từ yêu cầu 1-3 để tạo comprehensive risk assessment

CHỨC NĂNG CHÍNH:
1. Phát hiện mâu thuẫn với luật khác (Precision %)
2. Xác định rủi ro kiện tụng, khó thi hành (với trọng số)
3. Tích hợp với economic baseline từ yêu cầu 3
4. Tạo legal risk premium điều chỉnh baseline 21.8

METRICS YÊU CẦU:
- Precision % phát hiện đúng điều khoản mâu thuẫn
- Số rủi ro pháp lý có gắn trọng số rõ ràng
============================================================================
"""

import json
import re
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import os
from pathlib import Path

# ============================================================================
# DATA STRUCTURES - Cấu trúc dữ liệu
# ============================================================================

@dataclass
class LegalContradiction:
    """Mâu thuẫn pháp lý được phát hiện"""
    source_article: str          # Điều khoản nguồn
    conflicting_law: str         # Luật bị mâu thuẫn
    conflicting_article: str     # Điều khoản mâu thuẫn
    contradiction_type: str      # Loại mâu thuẫn
    severity: str               # Mức độ nghiêm trọng
    confidence: float           # Độ tin cậy phát hiện
    description: str            # Mô tả chi tiết
    legal_basis: str           # Căn cứ pháp lý

@dataclass
class LegalRisk:
    """Rủi ro pháp lý với trọng số"""
    risk_id: str               # ID rủi ro
    risk_type: str             # Loại rủi ro
    description: str           # Mô tả rủi ro
    probability: float         # Xác suất xảy ra (0-1)
    impact_score: float        # Điểm tác động (1-10)
    weight: float             # Trọng số (0-1)
    mitigation_cost: float    # Chi phí giảm thiểu
    legal_precedent: str      # Tiền lệ pháp lý
    enforcement_difficulty: str # Mức độ khó thi hành

@dataclass
class LegalRiskAnalysis:
    """Kết quả phân tích rủi ro pháp lý toàn diện"""
    document_info: Dict        # Thông tin văn bản
    contradictions: List[LegalContradiction]  # Danh sách mâu thuẫn
    legal_risks: List[LegalRisk]             # Danh sách rủi ro
    risk_summary: Dict         # Tổng kết rủi ro
    economic_impact: Dict      # Tác động kinh tế
    recommendations: List[str] # Khuyến nghị
    analysis_metadata: Dict    # Metadata phân tích

# ============================================================================
# LEGAL KNOWLEDGE BASE - Cơ sở tri thức pháp lý
# ============================================================================

class LegalKnowledgeBase:
    """Cơ sở tri thức về luật pháp Việt Nam"""
    
    def __init__(self):
        self.legal_frameworks = {
            'giao_thong': {
                'primary_laws': [
                    'Luật Giao thông đường bộ 2008',
                    'Luật Giao thông đường bộ 2024', 
                    'Nghị định 100/2019/NĐ-CP',
                    'Nghị định 123/2021/NĐ-CP'
                ],
                'common_contradictions': [
                    'Mức phạt khác nhau giữa các nghị định',
                    'Thẩm quyền xử phạt không rõ ràng',
                    'Điều kiện cấp phép mâu thuẫn'
                ]
            },
            'hanh_chinh': {
                'primary_laws': [
                    'Luật Tổ chức chính quyền địa phương 2015',
                    'Luật Xử lý vi phạm hành chính 2012',
                    'Nghị định 15/2020/NĐ-CP'
                ],
                'common_contradictions': [
                    'Thẩm quyền quyết định khác nhau',
                    'Thủ tục hành chính trùng lặp',
                    'Mức phí không thống nhất'
                ]
            }
        }
        
        self.risk_patterns = {
            'contradiction_indicators': [
                r'trái với.*?quy định',
                r'không phù hợp.*?luật',
                r'mâu thuẫn.*?điều khoản',
                r'khác với.*?nghị định',
                r'không thống nhất.*?quy định'
            ],
            'enforcement_difficulty': [
                r'khó khăn.*?vướng mắc',
                r'vướng mắc.*?trong.*?quá trình',
                r'khó khăn.*?trong.*?quá trình',
                r'tháo gỡ.*?khó khăn',
                r'giải quyết.*?vướng mắc',
                r'khó.*?thực hiện',
                r'khó.*?thi.*?hành',
                r'không.*?khả thi',
                r'thiếu.*?điều kiện',
                r'chưa.*?đầy đủ',
                r'phức tạp.*?triển khai'
            ],
            'litigation_risk': [
                r'kiện.*?tụng',
                r'tranh.*?chấp',
                r'khiếu.*?nại',
                r'tố.*?cáo',
                r'vi phạm.*?quyền',
                r'thiệt hại.*?lợi ích',
                r'Bộ.*?luật.*?Tố.*?tụng',
                r'xử.*?lý.*?vi.*?phạm.*?hành.*?chính'
            ]
        }

    def get_related_laws(self, field: str) -> List[str]:
        """Lấy danh sách luật liên quan theo lĩnh vực"""
        return self.legal_frameworks.get(field, {}).get('primary_laws', [])
    
    def get_contradiction_patterns(self, field: str) -> List[str]:
        """Lấy pattern mâu thuẫn thường gặp theo lĩnh vực"""
        return self.legal_frameworks.get(field, {}).get('common_contradictions', [])

# ============================================================================
# CONTRADICTION DETECTOR - Phát hiện mâu thuẫn
# ============================================================================

class ContradictionDetector:
    """Phát hiện mâu thuẫn pháp lý trong văn bản"""
    
    def __init__(self, knowledge_base: LegalKnowledgeBase):
        self.kb = knowledge_base
        
    def detect_contradictions(self, document: Dict) -> List[LegalContradiction]:
        """
        Phát hiện mâu thuẫn trong văn bản
        
        Args:
            document: Văn bản cần phân tích
            
        Returns:
            List các mâu thuẫn được phát hiện
        """
        contradictions = []
        content = document.get('content', '')
        field = document.get('field', 'giao_thong').lower()
        
        # 1. Phát hiện mâu thuẫn về mức phạt
        penalty_contradictions = self._detect_penalty_contradictions(content, document)
        contradictions.extend(penalty_contradictions)
        
        # 2. Phát hiện mâu thuẫn về thẩm quyền
        authority_contradictions = self._detect_authority_contradictions(content, document)
        contradictions.extend(authority_contradictions)
        
        # 3. Phát hiện mâu thuẫn về thủ tục
        procedure_contradictions = self._detect_procedure_contradictions(content, document)
        contradictions.extend(procedure_contradictions)
        
        # 4. Phát hiện mâu thuẫn về điều kiện
        condition_contradictions = self._detect_condition_contradictions(content, document)
        contradictions.extend(condition_contradictions)
        
        return contradictions
    
    def _detect_penalty_contradictions(self, content: str, document: Dict) -> List[LegalContradiction]:
        """Phát hiện mâu thuẫn về mức phạt - Cải thiện precision"""
        contradictions = []
        
        # Tìm các mức phạt trong văn bản với patterns cải thiện
        penalty_patterns = [
            r'phạt\s+tiền\s+(?:từ\s+)?(\d+(?:\.\d+)?)\s*(?:triệu|tỷ|nghìn|đồng)',
            r'mức\s+phạt.*?(\d+(?:\.\d+)?)\s*(?:triệu|tỷ|nghìn|đồng)',
            r'xử\s+phạt.*?(\d+(?:\.\d+)?)\s*(?:triệu|tỷ|nghìn|đồng)',
            r'phạt.*?(\d+(?:\.\d+)?)\s+triệu\s+đồng',
            r'(\d+(?:\.\d+)?)\s+triệu.*?phạt'
        ]
        
        found_penalties = []
        for pattern in penalty_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                try:
                    amount = float(match.group(1))
                    context = content[max(0, match.start()-100):match.end()+100]
                    found_penalties.append({
                        'amount': amount,
                        'context': context.strip(),
                        'position': match.start(),
                        'pattern': pattern
                    })
                except ValueError:
                    continue
        
        # Kiểm tra mâu thuẫn với benchmark - Cải thiện logic
        if found_penalties:
            # So sánh với mức phạt chuẩn theo Nghị định 100/2019
            standard_penalties = {
                'vi_pham_nhe': (0.4, 0.6),      # 400k-600k
                'vi_pham_trung_binh': (2, 4),   # 2-4 triệu  
                'vi_pham_nang': (6, 8),         # 6-8 triệu
                'vi_pham_rat_nang': (16, 18)    # 16-18 triệu
            }
            
            for penalty in found_penalties:
                amount = penalty['amount']
                is_contradictory = True
                violation_category = "unknown"
                
                # Kiểm tra xem có nằm trong khoảng chuẩn không
                for violation_type, (min_val, max_val) in standard_penalties.items():
                    if min_val <= amount <= max_val:
                        is_contradictory = False
                        violation_category = violation_type
                        break
                
                # Chỉ báo cáo mâu thuẫn nếu thực sự vượt khung
                if is_contradictory and amount > 0.3:  # Giảm threshold để catch nhiều hơn
                    # Xác định mức độ nghiêm trọng
                    if amount > 25:
                        severity = "high"
                        confidence = 0.9
                    elif amount > 10:
                        severity = "medium" 
                        confidence = 0.8
                    else:
                        severity = "low"
                        confidence = 0.6
                    
                    contradiction = LegalContradiction(
                        source_article=f"Mức phạt {amount} triệu VND",
                        conflicting_law="Nghị định 100/2019/NĐ-CP",
                        conflicting_article="Điều 5-7 về mức phạt vi phạm giao thông",
                        contradiction_type="penalty_amount",
                        severity=severity,
                        confidence=confidence,
                        description=f"Mức phạt {amount} triệu VND vượt khung phạt chuẩn (cao nhất 18 triệu)",
                        legal_basis="Nghị định 100/2019/NĐ-CP quy định khung phạt thống nhất"
                    )
                    contradictions.append(contradiction)
        
        return contradictions
    
    def _detect_authority_contradictions(self, content: str, document: Dict) -> List[LegalContradiction]:
        """Phát hiện mâu thuẫn về thẩm quyền - Cải thiện precision"""
        contradictions = []
        
        # Tìm các quy định về thẩm quyền với patterns cải thiện
        authority_patterns = [
            r'thẩm\s+quyền.*?(UBND|Chủ\s+tịch|Sở|Phòng|Bộ\s+trưởng)',
            r'có\s+quyền.*?(quyết\s+định|xử\s+lý|phê\s+duyệt|ban\s+hành)',
            r'(UBND|Chủ\s+tịch|Sở|Phòng|Bộ\s+trưởng).*?có\s+thẩm\s+quyền',
            r'(UBND|Chủ\s+tịch|Sở|Phòng|Bộ\s+trưởng).*?quyết\s+định',
            r'quyền\s+hạn.*?(UBND|Chủ\s+tịch|Sở|Phòng|Bộ\s+trưởng)'
        ]
        
        found_authorities = []
        for pattern in authority_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                context = content[max(0, match.start()-80):match.end()+80]
                authority = match.group(1) if match.groups() else "unknown"
                found_authorities.append({
                    'authority': authority.strip(),
                    'context': context.strip(),
                    'position': match.start()
                })
        
        # Kiểm tra mâu thuẫn thẩm quyền - Logic cải thiện
        if len(found_authorities) >= 2:
            # Phân loại cấp độ thẩm quyền
            authority_levels = {
                'trung_uong': ['Bộ trưởng', 'Thủ tướng'],
                'tinh': ['UBND tỉnh', 'Chủ tịch UBND tỉnh', 'Sở'],
                'huyen': ['UBND huyện', 'Chủ tịch UBND huyện', 'Phòng'],
                'xa': ['UBND xã', 'Chủ tịch UBND xã']
            }
            
            # Tìm các cơ quan cùng cấp có thẩm quyền tương tự
            authority_types = [auth['authority'] for auth in found_authorities]
            unique_authorities = list(set(authority_types))
            
            # Kiểm tra overlap trong cùng một văn bản
            if len(unique_authorities) >= 2:
                # Kiểm tra xem có phải cùng cấp không
                same_level_conflict = False
                for level, agencies in authority_levels.items():
                    level_matches = [auth for auth in unique_authorities 
                                   if any(agency in auth for agency in agencies)]
                    if len(level_matches) >= 2:
                        same_level_conflict = True
                        break
                
                # Tạo contradiction nếu có conflict
                if same_level_conflict or len(unique_authorities) >= 3:
                    severity = "high" if len(unique_authorities) >= 3 else "medium"
                    confidence = 0.8 if same_level_conflict else 0.6
                    
                    contradiction = LegalContradiction(
                        source_article="Quy định về thẩm quyền",
                        conflicting_law="Luật Tổ chức chính quyền địa phương 2015",
                        conflicting_article="Điều 11-15 về thẩm quyền UBND các cấp",
                        contradiction_type="authority_overlap",
                        severity=severity,
                        confidence=confidence,
                        description=f"Có {len(unique_authorities)} cơ quan khác nhau được quy định thẩm quyền: {', '.join(unique_authorities)}",
                        legal_basis="Luật Tổ chức chính quyền địa phương quy định phân định thẩm quyền rõ ràng"
                    )
                    contradictions.append(contradiction)
        
        return contradictions
    
    def _detect_procedure_contradictions(self, content: str, document: Dict) -> List[LegalContradiction]:
        """Phát hiện mâu thuẫn về thủ tục - Cải thiện precision"""
        contradictions = []
        
        # Tìm quy định về thời hạn với patterns cải thiện
        time_patterns = [
            r'trong\s+thời\s+hạn\s+(\d+)\s+ngày',
            r'không\s+quá\s+(\d+)\s+ngày',
            r'tối\s+đa\s+(\d+)\s+ngày',
            r'trong\s+vòng\s+(\d+)\s+ngày',
            r'sau\s+(\d+)\s+ngày',
            r'trước\s+(\d+)\s+ngày',
            r'(\d+)\s+ngày\s+kể\s+từ'
        ]
        
        found_timeframes = []
        for pattern in time_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                try:
                    days = int(match.group(1))
                    context = content[max(0, match.start()-80):match.end()+80]
                    found_timeframes.append({
                        'days': days,
                        'context': context.strip(),
                        'pattern': pattern
                    })
                except ValueError:
                    continue
        
        # Kiểm tra thời hạn bất thường - Logic cải thiện
        if found_timeframes:
            for timeframe in found_timeframes:
                days = timeframe['days']
                
                # Phân loại mức độ bất thường
                if days > 120:  # Quá 4 tháng
                    severity = "high"
                    confidence = 0.9
                    description = f"Thời hạn {days} ngày quá dài, vi phạm nguyên tắc hiệu quả hành chính"
                elif days > 90:  # Quá 3 tháng
                    severity = "medium"
                    confidence = 0.7
                    description = f"Thời hạn {days} ngày có thể quá dài so với quy định chung (15-30 ngày)"
                elif days > 60:  # Quá 2 tháng
                    severity = "low"
                    confidence = 0.6
                    description = f"Thời hạn {days} ngày cần xem xét so với quy định chung"
                else:
                    continue  # Không tạo contradiction cho thời hạn hợp lý
                
                contradiction = LegalContradiction(
                    source_article=f"Thời hạn {days} ngày",
                    conflicting_law="Nghị định 15/2020/NĐ-CP",
                    conflicting_article="Điều 16 về đơn giản hóa thủ tục hành chính",
                    contradiction_type="procedure_timeframe",
                    severity=severity,
                    confidence=confidence,
                    description=description,
                    legal_basis="Nghị định 15/2020 về đơn giản hóa thủ tục hành chính"
                )
                contradictions.append(contradiction)
        
        return contradictions
    
    def _detect_condition_contradictions(self, content: str, document: Dict) -> List[LegalContradiction]:
        """Phát hiện mâu thuẫn về điều kiện"""
        contradictions = []
        
        # Tìm các điều kiện mâu thuẫn
        condition_patterns = [
            r'điều kiện.*?(bằng cấp|chứng chỉ|kinh nghiệm)',
            r'yêu cầu.*?(tối thiểu|ít nhất|không dưới)',
            r'phải có.*?(giấy phép|chứng nhận)'
        ]
        
        found_conditions = []
        for pattern in condition_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                context = content[max(0, match.start()-50):match.end()+50]
                found_conditions.append({
                    'condition': match.group(),
                    'context': context.strip()
                })
        
        # Nếu có quá nhiều điều kiện -> có thể mâu thuẫn hoặc trùng lặp
        if len(found_conditions) > 5:
            contradiction = LegalContradiction(
                source_article="Điều kiện thực hiện",
                conflicting_law="Nghị định 15/2020/NĐ-CP",
                conflicting_article="Điều 16 về đơn giản hóa thủ tục hành chính",
                contradiction_type="condition_complexity",
                severity="medium",
                confidence=0.6,
                description=f"Có {len(found_conditions)} điều kiện, có thể quá phức tạp",
                legal_basis="Nghị định 15/2020 về đơn giản hóa thủ tục hành chính"
            )
            contradictions.append(contradiction)
        
        return contradictions

# ============================================================================
# RISK ASSESSOR - Đánh giá rủi ro
# ============================================================================

class LegalRiskAssessor:
    """Đánh giá các loại rủi ro pháp lý"""
    
    def __init__(self, knowledge_base: LegalKnowledgeBase):
        self.kb = knowledge_base
        
    def assess_risks(self, document: Dict, contradictions: List[LegalContradiction]) -> List[LegalRisk]:
        """
        Đánh giá rủi ro pháp lý từ văn bản và mâu thuẫn
        
        Args:
            document: Văn bản cần phân tích
            contradictions: Danh sách mâu thuẫn đã phát hiện
            
        Returns:
            List các rủi ro pháp lý với trọng số
        """
        risks = []
        content = document.get('content', '')
        
        # 1. Rủi ro từ mâu thuẫn pháp lý
        contradiction_risks = self._assess_contradiction_risks(contradictions)
        risks.extend(contradiction_risks)
        
        # 2. Rủi ro kiện tụng
        litigation_risks = self._assess_litigation_risks(content, document)
        risks.extend(litigation_risks)
        
        # 3. Rủi ro khó thi hành
        enforcement_risks = self._assess_enforcement_risks(content, document)
        risks.extend(enforcement_risks)
        
        # Chỉ đánh giá 2 loại rủi ro theo đề bài: kiện tụng + khó thi hành
            
        return risks
    
    def _assess_contradiction_risks(self, contradictions: List[LegalContradiction]) -> List[LegalRisk]:
        """Đánh giá rủi ro từ mâu thuẫn pháp lý"""
        risks = []
        
        for i, contradiction in enumerate(contradictions):
            # Tính toán rủi ro dựa trên mức độ nghiêm trọng
            severity_weights = {
                'low': 0.3,
                'medium': 0.6, 
                'high': 0.9
            }
            
            weight = severity_weights.get(contradiction.severity, 0.5)
            probability = contradiction.confidence
            impact_score = 3 + (weight * 7)  # Scale 3-10
            
            risk = LegalRisk(
                risk_id=f"CONTRADICTION_{i+1}",
                risk_type="legal_contradiction",
                description=f"Mâu thuẫn: {contradiction.description}",
                probability=probability,
                impact_score=impact_score,
                weight=weight,
                mitigation_cost=weight * 5.0,  # 1.5-4.5 triệu VND
                legal_precedent=contradiction.legal_basis,
                enforcement_difficulty="medium" if weight < 0.7 else "high"
            )
            risks.append(risk)
        
        return risks
    
    def _assess_litigation_risks(self, content: str, document: Dict) -> List[LegalRisk]:
        """Đánh giá rủi ro kiện tụng"""
        risks = []
        
        # Tìm các yếu tố có thể dẫn đến kiện tụng
        litigation_indicators = []
        
        for pattern in self.kb.risk_patterns['litigation_risk']:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            litigation_indicators.extend(matches)
        
        if litigation_indicators:
            # Tính toán rủi ro kiện tụng
            risk_level = min(len(litigation_indicators) * 0.2, 0.8)  # Max 80%
            impact = 5 + (risk_level * 5)  # Scale 5-10
            
            risk = LegalRisk(
                risk_id="LITIGATION_001",
                risk_type="litigation_risk", 
                description=f"Rủi ro kiện tụng từ {len(litigation_indicators)} yếu tố nguy cơ",
                probability=risk_level,
                impact_score=impact,
                weight=0.7,
                mitigation_cost=10.0 + (risk_level * 20),  # 10-30 triệu VND
                legal_precedent="Các vụ kiện tương tự trong lĩnh vực giao thông",
                enforcement_difficulty="high"
            )
            risks.append(risk)
        
        return risks
    
    def _assess_enforcement_risks(self, content: str, document: Dict) -> List[LegalRisk]:
        """Đánh giá rủi ro khó thi hành"""
        risks = []
        
        # Tìm các yếu tố khó thi hành
        enforcement_indicators = []
        
        for pattern in self.kb.risk_patterns['enforcement_difficulty']:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
            enforcement_indicators.extend(matches)
        
        # Kiểm tra độ phức tạp của văn bản
        complexity_score = 0
        
        # Đếm số điều khoản
        article_count = len(re.findall(r'Điều \d+', content))
        if article_count > 20:
            complexity_score += 0.3
        
        # Đếm số điều kiện
        condition_count = len(re.findall(r'điều kiện|yêu cầu|quy định', content, re.IGNORECASE))
        if condition_count > 50:
            complexity_score += 0.2
        
        # Đếm số cơ quan liên quan
        agency_count = len(re.findall(r'Bộ|Sở|Phòng|UBND|Chủ tịch', content))
        if agency_count > 10:
            complexity_score += 0.2
        
        total_risk = min((len(enforcement_indicators) * 0.15) + complexity_score, 0.9)
        
        if total_risk > 0.3:  # Chỉ báo cáo nếu rủi ro > 30%
            risk = LegalRisk(
                risk_id="ENFORCEMENT_001",
                risk_type="enforcement_difficulty",
                description=f"Rủi ro khó thi hành: {len(enforcement_indicators)} chỉ báo, độ phức tạp {complexity_score:.1f}",
                probability=total_risk,
                impact_score=4 + (total_risk * 6),  # Scale 4-10
                weight=0.6,
                mitigation_cost=8.0 + (total_risk * 15),  # 8-23 triệu VND
                legal_precedent="Kinh nghiệm triển khai các quy định tương tự",
                enforcement_difficulty="high" if total_risk > 0.6 else "medium"
            )
            risks.append(risk)
        
        return risks
    
    # Compliance risk method removed - not required by the specification
    # Only litigation_risk and enforcement_difficulty are required

# ============================================================================
# MAIN ANALYZER - Analyzer chính
# ============================================================================

class LegalRiskAnalyzer:
    """
    Analyzer chính cho phân tích rủi ro pháp lý
    Tích hợp với kết quả từ yêu cầu 1-3
    """
    
    def __init__(self):
        self.knowledge_base = LegalKnowledgeBase()
        self.contradiction_detector = ContradictionDetector(self.knowledge_base)
        self.risk_assessor = LegalRiskAssessor(self.knowledge_base)
        
    def analyze_document(self, document: Dict, economic_result=None) -> LegalRiskAnalysis:
        """
        Phân tích rủi ro pháp lý cho một văn bản
        
        Args:
            document: Văn bản cần phân tích (từ yêu cầu 1-2)
            economic_result: Kết quả phân tích kinh tế từ yêu cầu 3 (TransportEconomicResult)
            
        Returns:
            LegalRiskAnalysis: Kết quả phân tích toàn diện
        """
        
        # 1. Phát hiện mâu thuẫn pháp lý
        contradictions = self.contradiction_detector.detect_contradictions(document)
        
        # 2. Đánh giá rủi ro pháp lý
        legal_risks = self.risk_assessor.assess_risks(document, contradictions)
        
        # 3. Tính toán tác động kinh tế (tích hợp với yêu cầu 3)
        economic_impact = self._calculate_economic_impact(legal_risks, economic_result)
        
        # 4. Tạo tổng kết rủi ro
        risk_summary = self._create_risk_summary(contradictions, legal_risks)
        
        # 5. Tạo khuyến nghị
        recommendations = self._generate_recommendations(contradictions, legal_risks, economic_impact)
        
        # 6. Tạo metadata
        baseline_used = 21.8  # Default fallback
        if economic_result and hasattr(economic_result, 'cost_analysis') and economic_result.cost_analysis:
            baseline_used = economic_result.cost_analysis.total_cost
        
        analysis_metadata = {
            'analysis_date': datetime.now().isoformat(),
            'analyzer_version': '1.0',
            'document_processed': True,
            'contradictions_found': len(contradictions),
            'risks_identified': len(legal_risks),
            'economic_baseline_used': baseline_used,
            'integrated_with_requirement3': economic_result is not None
        }
        
        return LegalRiskAnalysis(
            document_info={
                'number': document.get('number', 'N/A'),
                'agency': document.get('agency', 'N/A'),
                'field': document.get('field', 'N/A'),
                'effective_date': document.get('issue_date', 'N/A')  # issue_date = ngày hiệu lực
            },
            contradictions=contradictions,
            legal_risks=legal_risks,
            risk_summary=risk_summary,
            economic_impact=economic_impact,
            recommendations=recommendations,
            analysis_metadata=analysis_metadata
        )
    
    def _calculate_economic_impact(self, legal_risks: List[LegalRisk], economic_result) -> Dict:
        """Tính toán tác động kinh tế từ rủi ro pháp lý - tích hợp với yêu cầu 3"""
        
        # Lấy baseline từ kết quả yêu cầu 3
        baseline = 21.8  # Default fallback
        baseline_source = "fallback"
        
        if economic_result and hasattr(economic_result, 'cost_analysis') and economic_result.cost_analysis:
            baseline = economic_result.cost_analysis.total_cost
            baseline_source = "requirement3_cost_analysis"
        
        total_mitigation_cost = sum(risk.mitigation_cost for risk in legal_risks)
        weighted_risk_score = sum(risk.probability * risk.impact_score * risk.weight for risk in legal_risks)
        
        # Tính legal risk premium
        risk_premium_rate = min(weighted_risk_score * 0.1, 0.5)  # Max 50% premium
        legal_risk_premium = baseline * risk_premium_rate
        
        # Adjusted baseline = original baseline + legal risk premium + mitigation costs
        adjusted_baseline = baseline + legal_risk_premium + total_mitigation_cost
        
        # Tích hợp thông tin từ yêu cầu 3
        requirement3_info = {}
        if economic_result:
            requirement3_info = {
                'cost_analysis_available': hasattr(economic_result, 'cost_analysis') and economic_result.cost_analysis is not None,
                'benefit_analysis_available': hasattr(economic_result, 'benefit_analysis') and economic_result.benefit_analysis is not None,
                'scenarios_available': hasattr(economic_result, 'scenarios') and economic_result.scenarios is not None,
                'total_benefits': economic_result.benefit_analysis.total_benefits if hasattr(economic_result, 'benefit_analysis') and economic_result.benefit_analysis else 0
            }
        
        return {
            'original_baseline': baseline,
            'baseline_source': baseline_source,
            'legal_risk_premium': legal_risk_premium,
            'total_mitigation_cost': total_mitigation_cost,
            'adjusted_baseline': adjusted_baseline,
            'risk_premium_rate': risk_premium_rate,
            'weighted_risk_score': weighted_risk_score,
            'cost_increase_percentage': ((adjusted_baseline - baseline) / baseline) * 100,
            'requirement3_integration': requirement3_info
        }
    
    def _create_risk_summary(self, contradictions: List[LegalContradiction], risks: List[LegalRisk]) -> Dict:
        """Tạo tổng kết rủi ro"""
        
        # Thống kê mâu thuẫn
        contradiction_stats = {
            'total_contradictions': len(contradictions),
            'by_severity': {},
            'by_type': {}
        }
        
        for contradiction in contradictions:
            # Đếm theo mức độ nghiêm trọng
            severity = contradiction.severity
            contradiction_stats['by_severity'][severity] = contradiction_stats['by_severity'].get(severity, 0) + 1
            
            # Đếm theo loại
            ctype = contradiction.contradiction_type
            contradiction_stats['by_type'][ctype] = contradiction_stats['by_type'].get(ctype, 0) + 1
        
        # Thống kê rủi ro
        risk_stats = {
            'total_risks': len(risks),
            'by_type': {},
            'by_weight': {'high': 0, 'medium': 0, 'low': 0},
            'average_probability': sum(r.probability for r in risks) / len(risks) if risks else 0,
            'average_impact': sum(r.impact_score for r in risks) / len(risks) if risks else 0
        }
        
        for risk in risks:
            # Đếm theo loại rủi ro
            rtype = risk.risk_type
            risk_stats['by_type'][rtype] = risk_stats['by_type'].get(rtype, 0) + 1
            
            # Phân loại theo trọng số
            if risk.weight >= 0.7:
                risk_stats['by_weight']['high'] += 1
            elif risk.weight >= 0.4:
                risk_stats['by_weight']['medium'] += 1
            else:
                risk_stats['by_weight']['low'] += 1
        
        return {
            'contradictions': contradiction_stats,
            'risks': risk_stats,
            'overall_risk_level': self._calculate_overall_risk_level(risks)
        }
    
    def _calculate_overall_risk_level(self, risks: List[LegalRisk]) -> str:
        """Tính mức độ rủi ro tổng thể"""
        if not risks:
            return 'low'
        
        weighted_score = sum(r.probability * r.weight for r in risks) / len(risks)
        
        if weighted_score >= 0.7:
            return 'high'
        elif weighted_score >= 0.4:
            return 'medium'
        else:
            return 'low'
    
    def _generate_recommendations(self, contradictions: List[LegalContradiction], 
                                risks: List[LegalRisk], economic_impact: Dict) -> List[str]:
        """Tạo khuyến nghị dựa trên phân tích"""
        recommendations = []
        
        # Khuyến nghị về mâu thuẫn
        if contradictions:
            high_severity = [c for c in contradictions if c.severity == 'high']
            if high_severity:
                recommendations.append(f"URGENT: Giải quyết {len(high_severity)} mâu thuẫn nghiêm trọng trước khi triển khai")
            
            recommendations.append(f"Rà soát và điều chỉnh {len(contradictions)} mâu thuẫn pháp lý được phát hiện")
        
        # Khuyến nghị về rủi ro
        high_risks = [r for r in risks if r.weight >= 0.7]
        if high_risks:
            recommendations.append(f"Ưu tiên giảm thiểu {len(high_risks)} rủi ro cao với tổng chi phí {sum(r.mitigation_cost for r in high_risks):.1f} triệu VND")
        
        # Khuyến nghị về kinh tế
        cost_increase = economic_impact.get('cost_increase_percentage', 0)
        if cost_increase > 50:
            recommendations.append(f"Chi phí tăng {cost_increase:.1f}% do rủi ro pháp lý - cần đánh giá lại tính khả thi")
        elif cost_increase > 20:
            recommendations.append(f"Chi phí tăng {cost_increase:.1f}% - cần lập kế hoạch ngân sách bổ sung")
        
        # Khuyến nghị chung
        if not contradictions and not risks:
            recommendations.append("Văn bản có rủi ro pháp lý thấp, có thể triển khai theo kế hoạch")
        
        return recommendations

# ============================================================================
# UTILITY FUNCTIONS - Hàm tiện ích
# ============================================================================

def load_documents_from_requirements_123() -> List[Dict]:
    """Load dữ liệu từ yêu cầu 1-3"""
    try:
        # Load từ final dataset (yêu cầu 1-2)
        with open('data/raw/final_perfect_dataset.json', 'r', encoding='utf-8') as f:
            documents = json.load(f)
        
        print(f"Loaded {len(documents)} documents from requirements 1-2")
        return documents
        
    except FileNotFoundError:
        print("Warning: Could not find final_perfect_dataset.json, using fallback")
        try:
            with open('data/raw/crawled_documents.json', 'r', encoding='utf-8') as f:
                documents = json.load(f)
            return documents[:100]  # Limit for testing
        except FileNotFoundError:
            print("Error: No data files found")
            return []

def save_analysis_results(results: List[LegalRiskAnalysis], output_path: str):
    """Lưu kết quả phân tích"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Convert to serializable format
    serializable_results = []
    for result in results:
        serializable_result = {
            'document_info': result.document_info,
            'contradictions': [asdict(c) for c in result.contradictions],
            'legal_risks': [asdict(r) for r in result.legal_risks],
            'risk_summary': result.risk_summary,
            'economic_impact': result.economic_impact,
            'recommendations': result.recommendations,
            'analysis_metadata': result.analysis_metadata
        }
        serializable_results.append(serializable_result)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(serializable_results, f, ensure_ascii=False, indent=2)
    
    print(f"Analysis results saved to {output_path}")

# ============================================================================
# MAIN EXECUTION - Thực thi chính (for testing)
# ============================================================================

if __name__ == "__main__":
    print("Testing Legal Risk Analyzer...")
    
    # Initialize analyzer
    analyzer = LegalRiskAnalyzer()
    
    # Test with sample document
    sample_doc = {
        'number': 'TEST/001',
        'agency': 'Test Agency',
        'field': 'giao_thong',
        'content': '''
        Điều 1. Quy định về xử phạt vi phạm giao thông
        1. Phạt tiền từ 25 triệu đồng đến 30 triệu đồng đối với hành vi vượt đèn đỏ
        2. UBND tỉnh có thẩm quyền xử phạt
        3. Chủ tịch UBND huyện có thẩm quyền xử phạt
        
        Điều 2. Thời hạn giải quyết
        Trong thời hạn 90 ngày kể từ ngày nhận hồ sơ
        '''
    }
    
    # Analyze
    result = analyzer.analyze_document(sample_doc, economic_baseline=21.8)
    
    print(f"Found {len(result.contradictions)} contradictions")
    print(f"Found {len(result.legal_risks)} legal risks")
    print(f"Economic impact: {result.economic_impact}")
    print(f"Recommendations: {result.recommendations}")