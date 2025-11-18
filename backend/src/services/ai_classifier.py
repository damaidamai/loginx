"""
AI Classifier服务 - T049 [US1]

AI分类器和规则引擎，负责判断页面适合性、计算置信度、进行失败原因分类，
以及执行基础试探性交互模拟和响应分析。
"""

import time
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import re

from ..core.logging import get_logger
from ..models.login_target import LoginForm, FormField

logger = get_logger(__name__)

class AIClassifier:
    """
    AI分类器 - 规则引擎和适合性判断系统
    
    主要功能：
    1. 规则引擎判断页面适合性
    2. 置信度计算
    3. 失败原因分类
    4. 基础试探性交互模拟
    5. 响应分析和分类
    """
    
    def __init__(self):
        """初始化AI分类器"""
        
        # 适合性评分权重
        self.scoring_weights = {
            'has_login_form': 0.4,      # 是否有登录表单
            'has_username_field': 0.2,  # 是否有用户名字段
            'has_password_field': 0.2,  # 是否有密码字段
            'no_captcha': 0.15,         # 无验证码
            'simple_structure': 0.05    # 结构简单
        }
        
        # 不适合因素扣分
        self.penalty_scores = {
            'complex_captcha': -0.6,    # 复杂验证码
            'no_login_form': -0.8,     # 无登录表单
            'missing_fields': -0.4,    # 缺少必要字段
            'excessive_fields': -0.2,  # 字段过多
            'javascript_heavy': -0.1   # 重度使用JavaScript
        }
        
        # 验证码复杂度评分
        self.captcha_complexity_scores = {
            'none': 1.0,
            'low': 0.3,
            'medium': 0.1,
            'high': -0.2,
            'unknown': 0.0
        }
        
        logger.info("AIClassifier服务已初始化")
    
    async def classify_suitability(self, 
                                 url: str,
                                 page_info: Dict[str, Any],
                                 login_form: Optional[LoginForm],
                                 form_fields: List[FormField],
                                 captcha_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        分类页面适合性
        
        Args:
            url: 页面URL
            page_info: 页面信息
            login_form: 登录表单
            form_fields: 表单字段列表
            captcha_info: 验证码信息
            
        Returns:
            Dict[str, Any]: 适合性评估结果
        """
        try:
            logger.info("开始AI适合性分类...")
            
            # 基础评分计算
            base_score = self._calculate_base_score(login_form, form_fields, captcha_info)
            
            # 验证码影响评估
            captcha_impact = self._assess_captcha_impact(captcha_info)
            
            # 表单结构评估
            structure_score = self._assess_form_structure(login_form, form_fields)
            
            # 页面技术特征评估
            tech_score = self._assess_technical_features(page_info, url)
            
            # 计算最终置信度
            final_confidence = self._calculate_final_confidence(
                base_score, captcha_impact, structure_score, tech_score
            )
            
            # 判断是否适合测试
            is_suitable = self._determine_suitability(final_confidence, captcha_info)
            
            # 生成分析摘要和推理
            summary, reasoning = self._generate_analysis_summary(
                is_suitable, final_confidence, login_form, form_fields, captcha_info
            )
            
            # 失败原因分析
            failure_reasons = self._analyze_failure_reasons(
                login_form, form_fields, captcha_info, final_confidence
            )
            
            result = {
                'is_suitable_for_testing': is_suitable,
                'confidence_score': final_confidence,
                'analysis_summary': summary,
                'reasoning': reasoning,
                'failure_reasons': failure_reasons,
                'scoring_breakdown': {
                    'base_score': base_score,
                    'captcha_impact': captcha_impact,
                    'structure_score': structure_score,
                    'tech_score': tech_score
                },
                'recommendations': self._generate_recommendations(
                    is_suitable, captcha_info, failure_reasons
                ),
                'classification_time': datetime.now().isoformat()
            }
            
            logger.info(f"AI分类完成: 适合={is_suitable}, 置信度={final_confidence:.2f}")
            return result
            
        except Exception as e:
            logger.error(f"AI分类失败: {str(e)}")
            return {
                'is_suitable_for_testing': False,
                'confidence_score': 0.0,
                'analysis_summary': '分类过程失败',
                'reasoning': f'AI分类过程发生错误: {str(e)}',
                'failure_reasons': ['分类失败'],
                'recommendations': ['请检查页面可访问性']
            }
    
    def _calculate_base_score(self, 
                            login_form: Optional[LoginForm], 
                            form_fields: List[FormField],
                            captcha_info: Dict[str, Any]) -> float:
        """计算基础评分"""
        score = 0.0
        
        try:
            # 检查是否有登录表单
            if login_form:
                score += self.scoring_weights['has_login_form']
            else:
                score += self.penalty_scores['no_login_form']
                return score  # 如果没有登录表单，直接返回
            
            # 检查必要字段
            has_username = any(f.field_type in ['username', 'email'] for f in form_fields)
            has_password = any(f.field_type == 'password' for f in form_fields)
            
            if has_username:
                score += self.scoring_weights['has_username_field']
            else:
                score += self.penalty_scores['missing_fields']
            
            if has_password:
                score += self.scoring_weights['has_password_field']
            else:
                score += self.penalty_scores['missing_fields']
            
            # 验证码影响
            captcha_type = captcha_info.get('type', 'none')
            captcha_complexity = captcha_info.get('complexity', 'none')
            
            if captcha_type == 'none':
                score += self.scoring_weights['no_captcha']
            else:
                complexity_score = self.captcha_complexity_scores.get(
                    captcha_complexity, 0.0
                )
                score += complexity_score * 0.5
            
            # 字段数量评估
            field_count = len(form_fields)
            if 2 <= field_count <= 4:
                score += self.scoring_weights['simple_structure']
            elif field_count > 8:
                score += self.penalty_scores['excessive_fields']
            
            return max(0.0, min(1.0, score))
            
        except Exception as e:
            logger.debug(f"基础评分计算失败: {str(e)}")
            return 0.0
    
    def _assess_captcha_impact(self, captcha_info: Dict[str, Any]) -> float:
        """评估验证码影响"""
        try:
            captcha_type = captcha_info.get('type', 'none')
            captcha_complexity = captcha_info.get('complexity', 'none')
            confidence = captcha_info.get('confidence', 0.0)
            
            # 基础影响分数
            impact_scores = {
                'none': 1.0,
                'image_text': 0.4,
                'slider': 0.2,
                'behavior_verification': 0.1,
                'other_protection': 0.6,
                'unknown': 0.5
            }
            
            base_impact = impact_scores.get(captcha_type, 0.5)
            
            # 根据复杂度调整
            complexity_multipliers = {
                'none': 1.0,
                'low': 0.8,
                'medium': 0.5,
                'high': 0.2,
                'unknown': 0.7
            }
            
            complexity_multiplier = complexity_multipliers.get(captcha_complexity, 0.7)
            
            # 根据检测置信度调整
            confidence_multiplier = 0.7 + (confidence * 0.3)  # 0.7 到 1.0
            
            final_impact = base_impact * complexity_multiplier * confidence_multiplier
            
            logger.debug(f"验证码影响评估: {captcha_type} -> {final_impact:.2f}")
            return final_impact
            
        except Exception as e:
            logger.debug(f"验证码影响评估失败: {str(e)}")
            return 0.5
    
    def _assess_form_structure(self, login_form: Optional[LoginForm], form_fields: List[FormField]) -> float:
        """评估表单结构"""
        try:
            if not login_form:
                return 0.0
            
            score = 0.5  # 基础分数
            
            # 字段类型多样性
            field_types = set(f.field_type for f in form_fields)
            expected_types = {'username', 'password', 'submit'}
            
            type_matches = len(field_types & expected_types)
            score += (type_matches / len(expected_types)) * 0.3
            
            # 字段置信度平均分
            if form_fields:
                avg_confidence = sum(f.confidence for f in form_fields) / len(form_fields)
                score += avg_confidence * 0.2
            
            # 提交按钮存在性
            if login_form.submit_button_selector:
                score += 0.1
            else:
                score -= 0.1
            
            # 表单方法检查
            if login_form.method.upper() == 'POST':
                score += 0.05
            else:
                score -= 0.05
            
            return max(0.0, min(1.0, score))
            
        except Exception as e:
            logger.debug(f"表单结构评估失败: {str(e)}")
            return 0.0
    
    def _assess_technical_features(self, page_info: Dict[str, Any], url: str) -> float:
        """评估页面技术特征"""
        try:
            score = 0.5  # 基础分数
            
            # URL特征
            parsed_url = urlparse(url)
            
            # HTTPS加分
            if parsed_url.scheme == 'https':
                score += 0.1
            
            # 常见登录路径加分
            login_paths = ['/login', '/signin', '/auth', '/user/login', '/account/login']
            if any(path in parsed_url.path.lower() for path in login_paths):
                score += 0.1
            
            # 响应时间评估
            response_time = page_info.get('response_time_ms', 0)
            if response_time > 0:
                if response_time < 2000:  # 2秒内
                    score += 0.1
                elif response_time > 10000:  # 超过10秒
                    score -= 0.1
            
            # 状态码检查
            status_code = page_info.get('status_code', 200)
            if status_code == 200:
                score += 0.05
            elif status_code >= 400:
                score -= 0.2
            
            return max(0.0, min(1.0, score))
            
        except Exception as e:
            logger.debug(f"技术特征评估失败: {str(e)}")
            return 0.0
    
    def _calculate_final_confidence(self, 
                                  base_score: float,
                                  captcha_impact: float,
                                  structure_score: float,
                                  tech_score: float) -> float:
        """计算最终置信度"""
        try:
            # 加权平均
            weights = {
                'base': 0.4,
                'captcha': 0.3,
                'structure': 0.2,
                'tech': 0.1
            }
            
            final_confidence = (
                base_score * weights['base'] +
                captcha_impact * weights['captcha'] +
                structure_score * weights['structure'] +
                tech_score * weights['tech']
            )
            
            # 确保在合理范围内
            final_confidence = max(0.0, min(1.0, final_confidence))
            
            logger.debug(f"最终置信度计算: {final_confidence:.3f}")
            return final_confidence
            
        except Exception as e:
            logger.debug(f"最终置信度计算失败: {str(e)}")
            return 0.0
    
    def _determine_suitability(self, confidence: float, captcha_info: Dict[str, Any]) -> bool:
        """判断是否适合测试"""
        try:
            captcha_type = captcha_info.get('type', 'none')
            
            # 基础置信度阈值
            base_threshold = 0.6
            
            # 根据验证码类型调整阈值
            threshold_adjustments = {
                'none': 0.0,
                'image_text': 0.1,
                'slider': 0.2,
                'behavior_verification': 0.3,
                'other_protection': 0.05,
                'unknown': 0.1
            }
            
            adjustment = threshold_adjustments.get(captcha_type, 0.1)
            final_threshold = base_threshold + adjustment
            
            is_suitable = confidence >= final_threshold
            
            logger.debug(f"适合性判断: {confidence:.2f} >= {final_threshold:.2f} -> {is_suitable}")
            return is_suitable
            
        except Exception as e:
            logger.debug(f"适合性判断失败: {str(e)}")
            return False
    
    def _generate_analysis_summary(self, 
                                 is_suitable: bool,
                                 confidence: float,
                                 login_form: Optional[LoginForm],
                                 form_fields: List[FormField],
                                 captcha_info: Dict[str, Any]) -> Tuple[str, str]:
        """生成分析摘要和推理"""
        try:
            captcha_type = captcha_info.get('type', 'none')
            
            if is_suitable:
                if captcha_type == 'none':
                    summary = "检测到标准登录表单，无验证码保护，非常适合自动化测试"
                    reasoning = "页面包含完整的登录表单结构，具备用户名和密码字段，无验证码保护机制"
                else:
                    summary = f"检测到登录表单，包含{captcha_type}类型验证码，可以进行测试但存在挑战"
                    reasoning = f"页面具备登录表单基本结构，但使用{captcha_type}验证码保护，增加测试难度"
            else:
                if not login_form:
                    summary = "未检测到登录表单，不适合自动化测试"
                    reasoning = "页面中不存在可识别的登录表单结构"
                else:
                    summary = f"检测到登录表单，但因{captcha_type}验证码保护，不适合自动化测试"
                    reasoning = f"虽然存在登录表单，但{captcha_type}验证码机制阻碍自动化测试"
            
            # 添加置信度信息
            if confidence >= 0.8:
                summary += f"，置信度很高({confidence:.2f})"
            elif confidence >= 0.6:
                summary += f"，置信度较高({confidence:.2f})"
            else:
                summary += f"，置信度较低({confidence:.2f})"
            
            return summary, reasoning
            
        except Exception as e:
            logger.debug(f"生成分析摘要失败: {str(e)}")
            return "分析过程出现问题", "无法生成详细分析"
    
    def _analyze_failure_reasons(self, 
                               login_form: Optional[LoginForm],
                               form_fields: List[FormField],
                               captcha_info: Dict[str, Any],
                               confidence: float) -> List[str]:
        """分析失败原因"""
        reasons = []
        
        try:
            # 检查表单相关原因
            if not login_form:
                reasons.append("未找到登录表单")
            else:
                # 检查字段缺失
                field_types = {f.field_type for f in form_fields}
                
                if 'username' not in field_types and 'email' not in field_types:
                    reasons.append("缺少用户名/邮箱字段")
                
                if 'password' not in field_types:
                    reasons.append("缺少密码字段")
                
                # 检查字段过多
                if len(form_fields) > 8:
                    reasons.append("表单字段过多，结构复杂")
            
            # 检查验证码相关原因
            captcha_type = captcha_info.get('type', 'none')
            if captcha_type != 'none':
                if captcha_type == 'behavior_verification':
                    reasons.append("使用行为验证码，反自动化能力强")
                elif captcha_type == 'slider':
                    reasons.append("使用滑块验证码，需要模拟复杂交互")
                elif captcha_type == 'image_text':
                    reasons.append("使用图片验证码，需要OCR识别")
                else:
                    reasons.append(f"使用{captcha_type}验证码保护")
            
            # 检查置信度相关原因
            if confidence < 0.4:
                reasons.append("检测置信度过低，结果不可靠")
            elif confidence < 0.6:
                reasons.append("检测置信度中等，建议人工确认")
            
            # 如果没有明确原因，添加通用原因
            if not reasons:
                reasons.append("综合评估不适合自动化测试")
            
            return reasons
            
        except Exception as e:
            logger.debug(f"失败原因分析失败: {str(e)}")
            return ["分析过程出现问题"]
    
    def _generate_recommendations(self, 
                                is_suitable: bool,
                                captcha_info: Dict[str, Any],
                                failure_reasons: List[str]) -> List[str]:
        """生成建议"""
        recommendations = []
        
        try:
            if is_suitable:
                recommendations.append("页面适合自动化测试，可以直接进行密码强度测试")
                
                captcha_type = captcha_info.get('type', 'none')
                if captcha_type != 'none':
                    if captcha_type == 'image_text':
                        recommendations.append("建议配置OCR服务处理图片验证码")
                    elif captcha_type == 'slider':
                        recommendations.append("建议集成滑块验证码处理模块")
                    recommendations.append("建议降低测试频率，避免触发反爬机制")
            else:
                recommendations.append("页面不适合直接自动化测试")
                
                # 根据失败原因给出具体建议
                for reason in failure_reasons:
                    if "验证码" in reason:
                        recommendations.append("考虑使用验证码识别服务或人工介入")
                    elif "缺少" in reason:
                        recommendations.append("请检查页面是否包含完整的登录表单")
                    elif "字段过多" in reason:
                        recommendations.append("建议简化测试方案，关注主要字段")
                    elif "置信度过低" in reason:
                        recommendations.append("建议人工检查页面，确认检测结果")
            
            return recommendations
            
        except Exception as e:
            logger.debug(f"生成建议失败: {str(e)}")
            return ["无法生成具体建议"]
    
    async def classify_probe_response(self, 
                                    probe_data: Dict[str, Any],
                                    original_url: str) -> Dict[str, Any]:
        """
        分类试探性交互响应
        
        Args:
            probe_data: 试探数据
            original_url: 原始URL
            
        Returns:
            Dict[str, Any]: 响应分类结果
        """
        try:
            response_status = probe_data.get('response_status', 'unknown')
            response_url = probe_data.get('response_url', '')
            response_time = probe_data.get('response_time_ms', 0)
            error_type = probe_data.get('error_type', 'none')
            
            classification = {
                'response_category': 'unknown',
                'is_successful_login': False,
                'is_failure_login': False,
                'is_protected_response': False,
                'security_level': 'unknown',
                'recommendation': 'unknown'
            }
            
            # URL变化分析
            url_changed = response_url != original_url
            redirected_to_error = any(keyword in response_url.lower() 
                                   for keyword in ['error', 'failed', 'invalid'])
            
            # 响应时间分析
            is_slow_response = response_time > 5000  # 5秒
            is_very_slow_response = response_time > 15000  # 15秒
            
            if response_status == 'success':
                if url_changed and not redirected_to_error:
                    classification.update({
                        'response_category': 'login_success',
                        'is_successful_login': True,
                        'security_level': 'low',
                        'recommendation': '测试登录成功，可以进行批量密码测试'
                    })
                else:
                    classification.update({
                        'response_category': 'login_failure',
                        'is_failure_login': True,
                        'security_level': 'medium',
                        'recommendation': '登录失败，可能是密码错误，可以继续测试'
                    })
            
            elif response_status == 'failed':
                if error_type in ['password_error', 'invalid_credentials']:
                    classification.update({
                        'response_category': 'credential_error',
                        'is_failure_login': True,
                        'security_level': 'medium',
                        'recommendation': '检测到密码错误提示，适合继续测试'
                    })
                elif error_type == 'account_locked':
                    classification.update({
                        'response_category': 'account_locked',
                        'is_protected_response': True,
                        'security_level': 'high',
                        'recommendation': '账户被锁定，建议降低测试频率'
                    })
                elif error_type == 'protection_triggered':
                    classification.update({
                        'response_category': 'protection_triggered',
                        'is_protected_response': True,
                        'security_level': 'high',
                        'recommendation': '触发了保护机制，建议暂停测试'
                    })
            
            elif response_status == 'blocked':
                classification.update({
                    'response_category': 'access_blocked',
                    'is_protected_response': True,
                    'security_level': 'very_high',
                    'recommendation': '访问被阻止，建议更换IP或降低频率'
                })
            
            # 响应时间调整安全等级
            if is_very_slow_response and classification['security_level'] != 'very_high':
                classification['security_level'] = 'high'
                classification['recommendation'] += ' (响应时间较长，可能存在延时检查)'
            
            return classification
            
        except Exception as e:
            logger.error(f"响应分类失败: {str(e)}")
            return {
                'response_category': 'classification_error',
                'is_successful_login': False,
                'is_failure_login': False,
                'is_protected_response': False,
                'security_level': 'unknown',
                'recommendation': '响应分类失败，建议人工检查'
            }
    
    def get_test_strategy(self, 
                         captcha_result: Dict[str, Any],
                         form_structure: Dict[str, Any]) -> Dict[str, Any]:
        """
        获取测试策略建议
        
        Args:
            captcha_result: 验证码检测结果
            form_structure: 表单结构信息
            
        Returns:
            Dict[str, Any]: 测试策略
        """
        try:
            strategy = {
                'recommended_approach': 'standard',
                'concurrency_level': 1,
                'delay_between_requests': 1.0,
                'max_retries': 3,
                'special_requirements': [],
                'risk_level': 'low'
            }
            
            captcha_type = captcha_result.get('type', 'none')
            captcha_complexity = captcha_result.get('complexity', 'none')
            
            # 根据验证码类型调整策略
            if captcha_type == 'none':
                strategy.update({
                    'recommended_approach': 'standard',
                    'concurrency_level': 5,
                    'delay_between_requests': 0.5
                })
            elif captcha_type == 'image_text':
                if captcha_complexity == 'low':
                    strategy.update({
                        'recommended_approach': 'ocr_assisted',
                        'concurrency_level': 2,
                        'delay_between_requests': 2.0,
                        'special_requirements': ['OCR识别服务']
                    })
                else:
                    strategy.update({
                        'recommended_approach': 'manual_intervention',
                        'concurrency_level': 1,
                        'delay_between_requests': 5.0,
                        'special_requirements': ['人工验证码输入'],
                        'risk_level': 'medium'
                    })
            elif captcha_type in ['slider', 'behavior_verification']:
                strategy.update({
                    'recommended_approach': 'specialized_tools',
                    'concurrency_level': 1,
                    'delay_between_requests': 10.0,
                    'special_requirements': ['专业验证码处理工具'],
                    'risk_level': 'high'
                })
            
            # 根据表单结构调整
            field_count = form_structure.get('field_count', 0)
            if field_count > 6:
                strategy['concurrency_level'] = min(strategy['concurrency_level'], 2)
                strategy['delay_between_requests'] *= 2
            
            return strategy
            
        except Exception as e:
            logger.error(f"生成测试策略失败: {str(e)}")
            return {
                'recommended_approach': 'conservative',
                'concurrency_level': 1,
                'delay_between_requests': 5.0,
                'max_retries': 1,
                'special_requirements': ['人工监督'],
                'risk_level': 'high'
            }