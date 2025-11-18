"""
FormDetector服务 - T047 [US1]

表单检测服务，负责识别和解析网页中的登录表单结构。
检测用户名、密码、验证码字段，识别提交按钮，并进行表单字段映射和验证。
"""

import re
from typing import Optional, List, Dict, Any, Tuple, Set
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup, Tag

from ..core.logging import get_logger
from ..models.login_target import LoginForm, FormField

logger = get_logger(__name__)

class FormDetector:
    """
    表单检测器 - 识别和解析登录表单
    
    主要功能：
    1. 识别登录表单结构
    2. 检测用户名、密码、验证码字段
    3. 识别提交按钮
    4. 表单字段映射和验证
    5. 支持多种表单类型
    """
    
    def __init__(self):
        """初始化表单检测器"""
        
        # 用户名字段关键词模式
        self.username_patterns = [
            r'user', r'username', r'login', r'email', r'account', r'id',
            r'用户名', r'登录名', r'邮箱', r'账号', r'用户', r'登录'
        ]
        
        # 密码字段关键词模式
        self.password_patterns = [
            r'password', r'pwd', r'pass', r'passwd', r'pin',
            r'密码', r'口令', r'PIN', r'验证码'
        ]
        
        # 验证码字段关键词模式
        self.captcha_patterns = [
            r'captcha', r'verify', r'code', r'security', r'check',
            r'验证码', r'验证', r'安全码', r'校验码', r'图片码'
        ]
        
        # 提交按钮关键词模式
        self.submit_patterns = [
            r'login', r'signin', r'submit', r'log\sin', r'sign\sin',
            r'登录', r'登入', r'提交', r'确认', r'进入', r'登陆'
        ]
        
        # 编译正则表达式
        self._compile_patterns()
        
        logger.info("FormDetector服务已初始化")
    
    def _compile_patterns(self):
        """编译正则表达式模式"""
        self.username_regex = re.compile('|'.join(self.username_patterns), re.IGNORECASE)
        self.password_regex = re.compile('|'.join(self.password_patterns), re.IGNORECASE)
        self.captcha_regex = re.compile('|'.join(self.captcha_patterns), re.IGNORECASE)
        self.submit_regex = re.compile('|'.join(self.submit_patterns), re.IGNORECASE)
    
    async def detect_login_form(self, html_content: str) -> Tuple[Optional[LoginForm], List[FormField]]:
        """
        检测登录表单
        
        Args:
            html_content: 页面HTML内容
            
        Returns:
            Tuple[Optional[LoginForm], List[FormField]]: (登录表单, 表单字段列表)
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            forms = soup.find_all('form')
            
            if not forms:
                logger.info("页面中没有找到任何表单")
                return None, []
            
            logger.info(f"找到 {len(forms)} 个表单，开始分析...")
            
            best_form = None
            best_fields = []
            best_score = 0
            
            for i, form in enumerate(forms):
                login_form, form_fields, score = self._analyze_form(form, i)
                
                if score > best_score:
                    best_form = login_form
                    best_fields = form_fields
                    best_score = score
            
            if best_form and best_score > 0.3:  # 设置最低置信度阈值
                logger.info(f"检测到最可能的登录表单，置信度: {best_score:.2f}")
                return best_form, best_fields
            else:
                logger.info("未找到可信的登录表单")
                return None, []
                
        except Exception as e:
            logger.error(f"表单检测失败: {str(e)}")
            return None, []
    
    def _analyze_form(self, form: Tag, form_index: int) -> Tuple[Optional[LoginForm], List[FormField], float]:
        """
        分析单个表单
        
        Args:
            form: BeautifulSoup表单元素
            form_index: 表单索引
            
        Returns:
            Tuple[Optional[LoginForm], List[FormField], float]: (登录表单, 字段列表, 置信度分数)
        """
        try:
            # 获取表单属性
            action = form.get('action', '')
            method = form.get('method', 'POST').upper()
            
            # 查找所有输入字段
            inputs = form.find_all(['input', 'button', 'select', 'textarea'])
            
            fields = []
            password_count = 0
            username_count = 0
            captcha_count = 0
            
            for input_elem in inputs:
                field = self._analyze_input_field(input_elem)
                if field:
                    fields.append(field)
                    
                    if field.field_type == 'password':
                        password_count += 1
                    elif field.field_type in ['username', 'email']:
                        username_count += 1
                    elif field.field_type == 'captcha':
                        captcha_count += 1
            
            # 计算登录表单置信度
            score = self._calculate_login_confidence(password_count, username_count, captcha_count, len(fields))
            
            # 查找提交按钮
            submit_button = self._find_submit_button(form)
            
            if score > 0:
                login_form = LoginForm(
                    action=action if action else None,
                    method=method,
                    fields=fields,
                    submit_button_selector=submit_button,
                    has_captcha=captcha_count > 0,
                    captcha_type='image_text' if captcha_count > 0 else None
                )
                
                logger.debug(f"表单 {form_index}: 置信度={score:.2f}, "
                           f"密码字段={password_count}, 用户名字段={username_count}, "
                           f"验证码字段={captcha_count}")
                
                return login_form, fields, score
            
            return None, fields, score
            
        except Exception as e:
            logger.error(f"分析表单失败: {str(e)}")
            return None, [], 0.0
    
    def _analyze_input_field(self, input_elem: Tag) -> Optional[FormField]:
        """
        分析输入字段
        
        Args:
            input_elem: BeautifulSoup输入元素
            
        Returns:
            Optional[FormField]: 表单字段信息
        """
        try:
            tag_name = input_elem.name.lower()
            
            # 获取字段属性
            field_type = input_elem.get('type', 'text').lower()
            field_name = input_elem.get('name', '')
            field_id = input_elem.get('id', '')
            placeholder = input_elem.get('placeholder', '')
            field_class = ' '.join(input_elem.get('class', []))
            
            # 构建选择器
            selector = self._build_selector(input_elem)
            
            # 收集所有属性
            attributes = {}
            for attr, value in input_elem.attrs.items():
                if isinstance(value, list):
                    attributes[attr] = ' '.join(value)
                else:
                    attributes[attr] = str(value)
            
            # 确定字段类型
            detected_type = self._determine_field_type(
                tag_name, field_type, field_name, field_id, 
                placeholder, field_class, input_elem.get_text(strip=True)
            )
            
            # 计算置信度
            confidence = self._calculate_field_confidence(
                detected_type, field_name, field_id, placeholder, field_class
            )
            
            return FormField(
                field_type=detected_type,
                field_name=field_name if field_name else None,
                field_id=field_id if field_id else None,
                placeholder=placeholder if placeholder else None,
                selector=selector,
                confidence=confidence,
                attributes=attributes
            )
            
        except Exception as e:
            logger.debug(f"分析输入字段失败: {str(e)}")
            return None
    
    def _build_selector(self, element: Tag) -> str:
        """
        构建CSS选择器
        
        Args:
            element: BeautifulSoup元素
            
        Returns:
            str: CSS选择器
        """
        try:
            # 优先使用ID
            if element.get('id'):
                return f"#{element['id']}"
            
            # 其次使用name属性
            if element.get('name'):
                tag = element.name.lower()
                return f"{tag}[name='{element['name']}']"
            
            # 再次使用class
            classes = element.get('class', [])
            if classes:
                tag = element.name.lower()
                class_selector = '.'.join(classes)
                return f"{tag}.{class_selector}"
            
            # 最后使用标签名
            return element.name.lower()
            
        except Exception:
            return element.name.lower()
    
    def _determine_field_type(self, 
                            tag_name: str, 
                            field_type: str, 
                            field_name: str, 
                            field_id: str,
                            placeholder: str, 
                            field_class: str, 
                            text_content: str) -> str:
        """
        确定字段类型
        
        Args:
            tag_name: 标签名
            field_type: input类型属性
            field_name: name属性
            field_id: id属性
            placeholder: placeholder属性
            field_class: class属性
            text_content: 文本内容
            
        Returns:
            str: 字段类型
        """
        # 合并所有可分析的文本
        analysis_text = ' '.join([field_name, field_id, placeholder, field_class, text_content]).lower()
        
        # 检查密码字段
        if (field_type == 'password' or 
            self.password_regex.search(analysis_text)):
            return 'password'
        
        # 检查验证码字段
        if (field_type in ['text', 'tel'] and 
            self.captcha_regex.search(analysis_text)):
            return 'captcha'
        
        # 检查邮箱字段
        if (field_type == 'email' or 
            re.search(r'email|邮箱', analysis_text)):
            return 'email'
        
        # 检查用户名字段
        if (field_type in ['text', 'tel'] and 
            self.username_regex.search(analysis_text)):
            return 'username'
        
        # 检查提交按钮
        if (tag_name in ['button', 'input'] and 
            field_type in ['submit', 'button'] and 
            self.submit_regex.search(analysis_text)):
            return 'submit'
        
        # 检查隐藏字段
        if field_type == 'hidden':
            # 进一步判断是否为CSRF token等
            if re.search(r'token|csrf|_token|authenticity', analysis_text):
                return 'token'
            return 'hidden'
        
        # 默认返回其他
        return 'other'
    
    def _calculate_field_confidence(self, 
                                  detected_type: str,
                                  field_name: str, 
                                  field_id: str, 
                                  placeholder: str, 
                                  field_class: str) -> float:
        """
        计算字段识别置信度
        
        Args:
            detected_type: 检测到的字段类型
            field_name: name属性
            field_id: id属性
            placeholder: placeholder属性
            field_class: class属性
            
        Returns:
            float: 置信度分数 (0-1)
        """
        confidence = 0.5  # 基础置信度
        
        analysis_text = ' '.join([field_name, field_id, placeholder, field_class]).lower()
        
        # 根据字段类型调整置信度
        if detected_type == 'password' and 'password' in field_type:
            confidence += 0.4
        elif detected_type == 'email' and 'email' in field_type:
            confidence += 0.4
        elif detected_type == 'submit' and 'submit' in field_type:
            confidence += 0.4
        
        # 根据属性匹配度调整
        if field_name and self._matches_pattern(detected_type, field_name):
            confidence += 0.2
        if field_id and self._matches_pattern(detected_type, field_id):
            confidence += 0.1
        if placeholder and self._matches_pattern(detected_type, placeholder):
            confidence += 0.1
        if field_class and self._matches_pattern(detected_type, field_class):
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _matches_pattern(self, field_type: str, text: str) -> bool:
        """
        检查文本是否匹配字段类型的模式
        
        Args:
            field_type: 字段类型
            text: 要检查的文本
            
        Returns:
            bool: 是否匹配
        """
        text = text.lower()
        
        if field_type == 'username':
            return bool(self.username_regex.search(text))
        elif field_type == 'password':
            return bool(self.password_regex.search(text))
        elif field_type == 'captcha':
            return bool(self.captcha_regex.search(text))
        elif field_type == 'submit':
            return bool(self.submit_regex.search(text))
        
        return False
    
    def _calculate_login_confidence(self, 
                                  password_count: int, 
                                  username_count: int, 
                                  captcha_count: int, 
                                  total_fields: int) -> float:
        """
        计算登录表单置信度
        
        Args:
            password_count: 密码字段数量
            username_count: 用户名字段数量
            captcha_count: 验证码字段数量
            total_fields: 总字段数量
            
        Returns:
            float: 置信度分数 (0-1)
        """
        score = 0.0
        
        # 密码字段是登录表单的强指标
        if password_count == 1:
            score += 0.4
        elif password_count > 1:
            score += 0.2  # 多个密码字段可能不是登录表单
        
        # 用户名字段是重要指标
        if username_count >= 1:
            score += 0.3
        
        # 验证码字段提升可信度
        if captcha_count >= 1:
            score += 0.1
        
        # 字段数量合理性
        if 2 <= total_fields <= 6:  # 典型的登录表单字段数量
            score += 0.1
        elif total_fields > 10:  # 字段太多可能不是登录表单
            score -= 0.2
        
        # 提交按钮存在性检查会在外层处理
        
        return min(score, 1.0)
    
    def _find_submit_button(self, form: Tag) -> Optional[str]:
        """
        查找提交按钮
        
        Args:
            form: 表单元素
            
        Returns:
            Optional[str]: 提交按钮选择器
        """
        try:
            # 查找各种类型的提交按钮
            submit_selectors = [
                'input[type="submit"]',
                'button[type="submit"]',
                'button:not([type])',
                'input[type="button"]'
            ]
            
            for selector in submit_selectors:
                buttons = form.select(selector)
                for button in buttons:
                    text = button.get_text(strip=True).lower()
                    value = button.get('value', '').lower()
                    
                    # 检查按钮文本或值是否匹配提交模式
                    if (self.submit_regex.search(text) or 
                        self.submit_regex.search(value) or
                        button.get('type') == 'submit'):
                        return self._build_selector(button)
            
            return None
            
        except Exception as e:
            logger.debug(f"查找提交按钮失败: {str(e)}")
            return None
    
    def validate_form_structure(self, form: LoginForm) -> Dict[str, Any]:
        """
        验证表单结构
        
        Args:
            form: 登录表单
            
        Returns:
            Dict[str, Any]: 验证结果
        """
        validation_result = {
            'is_valid': True,
            'issues': [],
            'warnings': []
        }
        
        try:
            # 检查必要字段
            username_fields = [f for f in form.fields if f.field_type in ['username', 'email']]
            password_fields = [f for f in form.fields if f.field_type == 'password']
            
            if not username_fields:
                validation_result['is_valid'] = False
                validation_result['issues'].append('缺少用户名/邮箱字段')
            
            if not password_fields:
                validation_result['is_valid'] = False
                validation_result['issues'].append('缺少密码字段')
            elif len(password_fields) > 1:
                validation_result['warnings'].append('检测到多个密码字段')
            
            # 检查提交按钮
            if not form.submit_button_selector:
                validation_result['warnings'].append('未找到明确的提交按钮')
            
            # 检查表单方法
            if form.method.upper() != 'POST':
                validation_result['warnings'].append(f'表单方法为 {form.method}，通常登录表单使用 POST')
            
            logger.debug(f"表单验证结果: {'有效' if validation_result['is_valid'] else '无效'}")
            
        except Exception as e:
            logger.error(f"表单验证失败: {str(e)}")
            validation_result['is_valid'] = False
            validation_result['issues'].append(f'验证过程错误: {str(e)}')
        
        return validation_result
    
    def get_field_mapping(self, form: LoginForm) -> Dict[str, str]:
        """
        获取字段映射
        
        Args:
            form: 登录表单
            
        Returns:
            Dict[str, str]: 字段类型到选择器的映射
        """
        mapping = {}
        
        try:
            for field in form.fields:
                if field.field_type in ['username', 'email', 'password', 'captcha']:
                    # 如果有多个同类型字段，选择置信度最高的
                    if (field.field_type not in mapping or 
                        field.confidence > mapping[field.field_type]['confidence']):
                        mapping[field.field_type] = {
                            'selector': field.selector,
                            'confidence': field.confidence,
                            'name': field.field_name,
                            'id': field.field_id
                        }
            
            logger.debug(f"生成字段映射: {list(mapping.keys())}")
            
        except Exception as e:
            logger.error(f"生成字段映射失败: {str(e)}")
        
        return mapping