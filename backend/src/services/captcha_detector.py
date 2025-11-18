"""
CaptchaDetector服务 - T048 [US1]

验证码检测服务，负责识别各种类型的验证码和自动化防护机制。
检测图片验证码、滑块验证码、reCAPTCHA等，评估验证码复杂度，并返回不适合性判断。
"""

import re
from typing import Dict, Any, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

from ..core.logging import get_logger

logger = get_logger(__name__)

class CaptchaDetector:
    """
    验证码检测器 - 识别各种类型的验证码和防护机制
    
    主要功能：
    1. 检测验证码类型（图片、滑块、reCAPTCHA等）
    2. 验证码复杂度评估
    3. 识别自动化防护机制
    4. 返回不适合性判断原因
    """
    
    def __init__(self):
        """初始化验证码检测器"""
        
        # 图片验证码检测模式
        self.image_captcha_patterns = [
            r'captcha', r'verify', r'code', r'security', r'check',
            r'验证码', r'验证', r'安全码', r'校验码', r'图片码',
            r'vcode', r'auth_code', r'security_code'
        ]
        
        # 滑块验证码检测模式
        self.slider_captcha_patterns = [
            r'slider', r'drag', r'slide', r'puzzle', r'piece',
            r'滑块', r'拖动', r'滑动', r'拼图', r'滑动验证',
            r'geetest', r'captcha-slider', r'drag-captcha'
        ]
        
        # Google reCAPTCHA检测模式
        self.recaptcha_patterns = [
            r'recaptcha', r'google.*recaptcha', r'g-recaptcha',
            r'not.*robot', r'我.*不是.*机器人', r'robot.*check'
        ]
        
        # 行为验证码检测模式
        self.behavior_captcha_patterns = [
            r'behavior', r'analysis', r'detection', r'anti.*bot',
            r'行为验证', r'智能验证', r'无感知验证', r'风险控制',
            r'risk.*control', r'anti.*automation', r'bot.*protection'
        ]
        
        # 复杂验证码特征
        self.complex_captcha_indicators = [
            'canvas', 'webgl', 'audio.*captcha', 'video.*captcha',
            '3d.*captcha', 'animation.*captcha', 'dynamic.*captcha'
        ]
        
        # 编译正则表达式
        self._compile_patterns()
        
        logger.info("CaptchaDetector服务已初始化")
    
    def _compile_patterns(self):
        """编译正则表达式模式"""
        self.image_captcha_regex = re.compile('|'.join(self.image_captcha_patterns), re.IGNORECASE)
        self.slider_captcha_regex = re.compile('|'.join(self.slider_captcha_patterns), re.IGNORECASE)
        self.recaptcha_regex = re.compile('|'.join(self.recaptcha_patterns), re.IGNORECASE)
        self.behavior_captcha_regex = re.compile('|'.join(self.behavior_captcha_patterns), re.IGNORECASE)
        self.complex_captcha_regex = re.compile('|'.join(self.complex_captcha_indicators), re.IGNORECASE)
    
    async def detect_captcha(self, html_content: str, page_url: str) -> Dict[str, Any]:
        """
        检测页面中的验证码
        
        Args:
            html_content: 页面HTML内容
            page_url: 页面URL
            
        Returns:
            Dict[str, Any]: 验证码检测结果
        """
        try:
            logger.info("开始检测验证码...")
            
            detection_result = {
                'type': 'none',
                'confidence': 0.0,
                'complexity': 'none',
                'indicators': [],
                'reasoning': '',
                'is_automation_unfriendly': False,
                'test_difficulty': 'easy'
            }
            
            # 转换为小写便于匹配
            html_lower = html_content.lower()
            
            # 检测各种类型的验证码
            captcha_detections = []
            
            # 1. 检测图片验证码
            image_captcha = await self._detect_image_captcha(html_content, html_lower)
            if image_captcha['detected']:
                captcha_detections.append(image_captcha)
            
            # 2. 检测滑块验证码
            slider_captcha = await self._detect_slider_captcha(html_content, html_lower)
            if slider_captcha['detected']:
                captcha_detections.append(slider_captcha)
            
            # 3. 检测Google reCAPTCHA
            recaptcha = await self._detect_recaptcha(html_content, html_lower)
            if recaptcha['detected']:
                captcha_detections.append(recaptcha)
            
            # 4. 检测行为验证码
            behavior_captcha = await self._detect_behavior_captcha(html_content, html_lower)
            if behavior_captcha['detected']:
                captcha_detections.append(behavior_captcha)
            
            # 5. 检测其他防护机制
            other_protection = await self._detect_other_protection(html_content, html_lower, page_url)
            if other_protection['detected']:
                captcha_detections.append(other_protection)
            
            # 选择最可信的检测结果
            if captcha_detections:
                best_detection = max(captcha_detections, key=lambda x: x['confidence'])
                detection_result.update(best_detection)
                
                # 评估复杂度
                complexity_info = await self._assess_complexity(
                    detection_result['type'], html_content, html_lower
                )
                detection_result.update(complexity_info)
                
                # 判断对自动化的友好程度
                automation_info = await self._assess_automation_friendliness(
                    detection_result['type'], detection_result['complexity']
                )
                detection_result.update(automation_info)
                
                logger.info(f"检测到验证码: 类型={detection_result['type']}, "
                           f"置信度={detection_result['confidence']:.2f}, "
                           f"复杂度={detection_result['complexity']}")
            else:
                detection_result['reasoning'] = '未检测到明显的验证码或防护机制'
                logger.info("未检测到验证码")
            
            return detection_result
            
        except Exception as e:
            logger.error(f"验证码检测失败: {str(e)}")
            return {
                'type': 'unknown',
                'confidence': 0.0,
                'complexity': 'unknown',
                'indicators': [],
                'reasoning': f'检测过程发生错误: {str(e)}',
                'is_automation_unfriendly': False,
                'test_difficulty': 'unknown'
            }
    
    async def _detect_image_captcha(self, html_content: str, html_lower: str) -> Dict[str, Any]:
        """检测图片验证码"""
        try:
            indicators = []
            confidence = 0.0
            
            # 检查图片元素
            img_matches = re.finditer(r'<img[^>]*>', html_lower)
            for match in img_matches:
                img_tag = match.group()
                
                # 检查图片URL或属性
                if (self.image_captcha_regex.search(img_tag) or
                    'captcha' in img_tag or 'verify' in img_tag):
                    indicators.append(f'图片元素: {img_tag[:100]}...')
                    confidence += 0.3
            
            # 检查输入字段
            input_matches = re.finditer(r'<input[^>]*>', html_lower)
            for match in input_matches:
                input_tag = match.group()
                
                if (self.image_captcha_regex.search(input_tag) or
                    re.search(r'text.*captcha|captcha.*text', input_tag)):
                    indicators.append(f'输入字段: {input_tag[:100]}...')
                    confidence += 0.2
            
            # 检查脚本
            script_matches = re.finditer(r'<script[^>]*>.*?</script>', html_content, re.DOTALL)
            for match in script_matches:
                script_content = match.group()
                if self.image_captcha_regex.search(script_content):
                    indicators.append('脚本包含验证码逻辑')
                    confidence += 0.1
            
            # 检查验证码相关URL
            url_patterns = [
                r'/captcha', r'/verify', r'/code', r'/vcode',
                r'captcha\.php', r'verify\.php', r'code\.php'
            ]
            for pattern in url_patterns:
                if re.search(pattern, html_lower):
                    indicators.append(f'验证码URL模式: {pattern}')
                    confidence += 0.1
            
            # 限制置信度范围
            confidence = min(confidence, 0.9)
            
            return {
                'detected': confidence > 0.3,
                'type': 'image_text' if confidence > 0.3 else 'none',
                'confidence': confidence,
                'indicators': indicators,
                'reasoning': f'发现 {len(indicators)} 个图片验证码特征'
            }
            
        except Exception as e:
            logger.debug(f"图片验证码检测失败: {str(e)}")
            return {'detected': False, 'type': 'none', 'confidence': 0.0}
    
    async def _detect_slider_captcha(self, html_content: str, html_lower: str) -> Dict[str, Any]:
        """检测滑块验证码"""
        try:
            indicators = []
            confidence = 0.0
            
            # 检查滑块相关元素
            slider_patterns = [
                r'slider.*captcha', r'drag.*captcha', r'puzzle.*captcha',
                r'slider.*verify', r'drag.*verify', r'slide.*verify',
                r'geetest', r'极验'
            ]
            
            for pattern in slider_patterns:
                if re.search(pattern, html_lower):
                    indicators.append(f'滑块模式: {pattern}')
                    confidence += 0.3
            
            # 检查滑块HTML结构
            slider_html_patterns = [
                r'<div[^>]*class[^>]*slider',
                r'<div[^>]*id[^>]*slider',
                r'canvas.*slider', r'drag.*track'
            ]
            
            for pattern in slider_html_patterns:
                if re.search(pattern, html_lower):
                    indicators.append(f'滑块HTML结构: {pattern}')
                    confidence += 0.2
            
            # 检查特定验证码提供商
            provider_patterns = [
                r'geetest\.com', r'gt\.geetest\.com',
                r'captcha\.com.*slider', r'ycapi\.com'
            ]
            
            for pattern in provider_patterns:
                if re.search(pattern, html_lower):
                    indicators.append(f'滑块验证码提供商: {pattern}')
                    confidence += 0.4
            
            confidence = min(confidence, 0.9)
            
            return {
                'detected': confidence > 0.3,
                'type': 'slider' if confidence > 0.3 else 'none',
                'confidence': confidence,
                'indicators': indicators,
                'reasoning': f'发现 {len(indicators)} 个滑块验证码特征'
            }
            
        except Exception as e:
            logger.debug(f"滑块验证码检测失败: {str(e)}")
            return {'detected': False, 'type': 'none', 'confidence': 0.0}
    
    async def _detect_recaptcha(self, html_content: str, html_lower: str) -> Dict[str, Any]:
        """检测Google reCAPTCHA"""
        try:
            indicators = []
            confidence = 0.0
            
            # 检查reCAPTCHA相关元素
            recaptcha_patterns = [
                r'g-recaptcha', r'google\.com/recaptcha',
                r'recaptcha.*api\.js', r'www\.google\.com/recaptcha'
            ]
            
            for pattern in recaptcha_patterns:
                if re.search(pattern, html_lower):
                    indicators.append(f'reCAPTCHA模式: {pattern}')
                    confidence += 0.4
            
            # 检查reCAPTCHA文本
            recaptcha_text_patterns = [
                r'i\'m not a robot', r'not.*robot',
                r'我.*不是.*机器人', r'机器人.*检查'
            ]
            
            for pattern in recaptcha_text_patterns:
                if re.search(pattern, html_lower):
                    indicators.append(f'reCAPTCHA文本: {pattern}')
                    confidence += 0.3
            
            # 检查reCAPTCHA类名
            if 'g-recaptcha' in html_lower:
                indicators.append('g-recaptcha类名')
                confidence += 0.3
            
            # 检查reCAPTCHA数据属性
            if 'data-sitekey' in html_lower:
                indicators.append('reCAPTCHA sitekey')
                confidence += 0.2
            
            confidence = min(confidence, 0.95)
            
            return {
                'detected': confidence > 0.3,
                'type': 'behavior_verification' if confidence > 0.3 else 'none',
                'confidence': confidence,
                'indicators': indicators,
                'reasoning': f'发现 {len(indicators)} 个reCAPTCHA特征'
            }
            
        except Exception as e:
            logger.debug(f"reCAPTCHA检测失败: {str(e)}")
            return {'detected': False, 'type': 'none', 'confidence': 0.0}
    
    async def _detect_behavior_captcha(self, html_content: str, html_lower: str) -> Dict[str, Any]:
        """检测行为验证码"""
        try:
            indicators = []
            confidence = 0.0
            
            # 检查行为验证模式
            if self.behavior_captcha_regex.search(html_lower):
                indicators.append('行为验证关键词')
                confidence += 0.3
            
            # 检查智能验证相关特征
            smart_patterns = [
                r'智能验证', r'无感知验证', r'风险控制',
                r'smart.*captcha', r'risk.*control', r'bot.*detection'
            ]
            
            for pattern in smart_patterns:
                if re.search(pattern, html_lower):
                    indicators.append(f'智能验证模式: {pattern}')
                    confidence += 0.2
            
            # 检查复杂脚本特征
            complex_patterns = [
                r'fingerprint', r'canvas.*fingerprint', r'webgl.*fingerprint',
                r'device.*fingerprint', r'browser.*fingerprint'
            ]
            
            for pattern in complex_patterns:
                if re.search(pattern, html_lower):
                    indicators.append(f'复杂检测: {pattern}')
                    confidence += 0.3
            
            confidence = min(confidence, 0.9)
            
            return {
                'detected': confidence > 0.3,
                'type': 'behavior_verification' if confidence > 0.3 else 'none',
                'confidence': confidence,
                'indicators': indicators,
                'reasoning': f'发现 {len(indicators)} 个行为验证特征'
            }
            
        except Exception as e:
            logger.debug(f"行为验证码检测失败: {str(e)}")
            return {'detected': False, 'type': 'none', 'confidence': 0.0}
    
    async def _detect_other_protection(self, html_content: str, html_lower: str, page_url: str) -> Dict[str, Any]:
        """检测其他防护机制"""
        try:
            indicators = []
            confidence = 0.0
            
            # 检查CSRF防护
            csrf_patterns = [
                r'csrf.*token', r'_token', r'authenticity.*token',
                r'xsrf.*token', r'anti.*csrf'
            ]
            
            for pattern in csrf_patterns:
                if re.search(pattern, html_lower):
                    indicators.append(f'CSRF防护: {pattern}')
                    confidence += 0.1
            
            # 检查请求频率限制
            rate_limit_patterns = [
                r'rate.*limit', r'请求.*限制', r'frequency.*limit',
                r'too.*many.*requests', r'429'
            ]
            
            for pattern in rate_limit_patterns:
                if re.search(pattern, html_lower):
                    indicators.append(f'频率限制: {pattern}')
                    confidence += 0.1
            
            # 检查User-Agent检测
            ua_patterns = [
                r'user.*agent.*check', r'browser.*detect',
                r'bot.*detect', r'automation.*detect'
            ]
            
            for pattern in ua_patterns:
                if re.search(pattern, html_lower):
                    indicators.append(f'User-Agent检测: {pattern}')
                    confidence += 0.15
            
            confidence = min(confidence, 0.5)
            
            return {
                'detected': confidence > 0.2,
                'type': 'other_protection' if confidence > 0.2 else 'none',
                'confidence': confidence,
                'indicators': indicators,
                'reasoning': f'发现 {len(indicators)} 个其他防护特征'
            }
            
        except Exception as e:
            logger.debug(f"其他防护检测失败: {str(e)}")
            return {'detected': False, 'type': 'none', 'confidence': 0.0}
    
    async def _assess_complexity(self, captcha_type: str, html_content: str, html_lower: str) -> Dict[str, Any]:
        """评估验证码复杂度"""
        try:
            complexity_score = 0.0
            complexity_level = 'low'
            
            if captcha_type == 'none':
                return {'complexity': 'none', 'complexity_score': 0.0}
            
            # 基础复杂度评分
            base_complexity = {
                'image_text': 0.3,
                'slider': 0.5,
                'behavior_verification': 0.7,
                'other_protection': 0.2
            }
            
            complexity_score = base_complexity.get(captcha_type, 0.0)
            
            # 检查复杂特征
            if self.complex_captcha_regex.search(html_lower):
                complexity_score += 0.2
            
            # 检查Canvas/WebGL使用
            if re.search(r'canvas|webgl', html_lower):
                complexity_score += 0.1
            
            # 检查音频验证码
            if re.search(r'audio.*captcha|sound.*captcha', html_lower):
                complexity_score += 0.2
            
            # 检查动态验证码
            if re.search(r'animation|dynamic|javascript.*captcha', html_lower):
                complexity_score += 0.1
            
            # 确定复杂度级别
            if complexity_score <= 0.3:
                complexity_level = 'low'
            elif complexity_score <= 0.6:
                complexity_level = 'medium'
            else:
                complexity_level = 'high'
            
            return {
                'complexity': complexity_level,
                'complexity_score': min(complexity_score, 1.0)
            }
            
        except Exception as e:
            logger.debug(f"复杂度评估失败: {str(e)}")
            return {'complexity': 'unknown', 'complexity_score': 0.0}
    
    async def _assess_automation_friendliness(self, captcha_type: str, complexity: str) -> Dict[str, Any]:
        """评估对自动化的友好程度"""
        try:
            is_automation_unfriendly = False
            test_difficulty = 'easy'
            
            # 根据验证码类型判断
            if captcha_type == 'none':
                is_automation_unfriendly = False
                test_difficulty = 'easy'
            elif captcha_type == 'image_text':
                is_automation_unfriendly = True
                test_difficulty = 'medium'
            elif captcha_type == 'slider':
                is_automation_unfriendly = True
                test_difficulty = 'hard'
            elif captcha_type == 'behavior_verification':
                is_automation_unfriendly = True
                test_difficulty = 'very_hard'
            elif captcha_type == 'other_protection':
                is_automation_unfriendly = False
                test_difficulty = 'easy'
            
            # 根据复杂度调整
            if complexity == 'high':
                test_difficulty = 'very_hard'
            elif complexity == 'medium' and test_difficulty == 'easy':
                test_difficulty = 'medium'
            
            # 其他防护机制也会增加测试难度
            if captcha_type == 'other_protection':
                test_difficulty = 'medium'
            
            return {
                'is_automation_unfriendly': is_automation_unfriendly,
                'test_difficulty': test_difficulty
            }
            
        except Exception as e:
            logger.debug(f"自动化友好度评估失败: {str(e)}")
            return {
                'is_automation_unfriendly': False,
                'test_difficulty': 'unknown'
            }
    
    def get_captcha_recommendations(self, captcha_result: Dict[str, Any]) -> List[str]:
        """
        获取验证码处理建议
        
        Args:
            captcha_result: 验证码检测结果
            
        Returns:
            List[str]: 建议列表
        """
        recommendations = []
        
        try:
            captcha_type = captcha_result.get('type', 'none')
            complexity = captcha_result.get('complexity', 'none')
            confidence = captcha_result.get('confidence', 0.0)
            
            if captcha_type == 'none':
                recommendations.append("无验证码，适合自动化测试")
            
            elif captcha_type == 'image_text':
                if complexity == 'low':
                    recommendations.append("简单图片验证码，可考虑OCR识别")
                else:
                    recommendations.append("复杂图片验证码，自动化测试困难")
                    recommendations.append("建议考虑第三方验证码识别服务")
            
            elif captcha_type == 'slider':
                recommendations.append("滑块验证码，需要模拟拖动行为")
                recommendations.append("建议使用专门的滑块验证码处理方案")
            
            elif captcha_type == 'behavior_verification':
                recommendations.append("行为验证码，反自动化能力强")
                recommendations.append("不建议尝试自动化绕过")
                recommendations.append("建议考虑人工介入或其他方案")
            
            elif captcha_type == 'other_protection':
                recommendations.append("存在其他安全防护机制")
                recommendations.append("建议分析具体的防护类型")
            
            # 根据置信度给出建议
            if confidence < 0.5:
                recommendations.append("检测置信度较低，建议人工确认")
            
        except Exception as e:
            logger.error(f"生成验证码建议失败: {str(e)}")
            recommendations.append("无法生成具体建议")
        
        return recommendations