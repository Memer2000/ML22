"""
Plugin validation and security checking for safe plugin execution.
"""

import ast
import hashlib
import logging
import re
from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of plugin validation."""
    is_valid: bool
    security_score: float
    issues: List[str]
    warnings: List[str]
    code_hash: str
    validated_at: str


class SecurityChecker:
    """Security checker for plugin code analysis."""
    
    def __init__(self):
        """Initialize security checker."""
        
        # Forbidden operations
        self.forbidden_imports = {
            'os', 'sys', 'subprocess', 'socket', 'urllib', 'requests',
            'http', 'ftplib', 'smtplib', 'telnetlib', 'paramiko',
            'fabric', 'pickle', 'marshal', 'shelve', 'dbm'
        }
        
        # Forbidden function calls
        self.forbidden_functions = {
            'exec', 'eval', 'compile', '__import__', 'getattr',
            'setattr', 'delattr', 'hasattr', 'vars', 'globals',
            'locals', 'dir', 'open', 'file', 'input', 'raw_input'
        }
        
        # Forbidden attributes/methods
        self.forbidden_attributes = {
            '__class__', '__bases__', '__subclasses__', '__globals__',
            '__builtins__', '__dict__', '__module__', '__file__',
            '__name__', '__doc__', '__package__'
        }
        
        # Dangerous patterns
        self.dangerous_patterns = [
            r'__.*__',  # Dunder methods
            r'\.system\(',  # System calls
            r'\.popen\(',  # Process opening
            r'\.spawn\(',  # Process spawning
            r'\.fork\(',   # Process forking
            r'\.kill\(',   # Process killing
            r'\.remove\(', # File removal
            r'\.delete\(', # File deletion
            r'\.unlink\(', # File unlinking
            r'\.rmdir\(',  # Directory removal
            r'\.chmod\(',  # Permission changes
            r'\.chown\(',  # Ownership changes
        ]
        
        logger.info("SecurityChecker initialized with security rules")
    
    def analyze_code_security(self, code: str) -> Dict[str, Any]:
        """
        Analyze code for security vulnerabilities.
        
        Args:
            code: Plugin code to analyze
        
        Returns:
            Security analysis results
        """
        try:
            security_report = {
                'security_score': 100.0,
                'issues': [],
                'warnings': [],
                'forbidden_imports': [],
                'forbidden_functions': [],
                'dangerous_patterns': [],
                'ast_analysis': {}
            }
            
            # Check for forbidden imports
            forbidden_imports = self._check_imports(code)
            if forbidden_imports:
                security_report['forbidden_imports'] = forbidden_imports
                security_report['issues'].extend([
                    f"Forbidden import detected: {imp}" for imp in forbidden_imports
                ])
                security_report['security_score'] -= len(forbidden_imports) * 20
            
            # Check for forbidden function calls
            forbidden_functions = self._check_function_calls(code)
            if forbidden_functions:
                security_report['forbidden_functions'] = forbidden_functions
                security_report['issues'].extend([
                    f"Forbidden function call detected: {func}" for func in forbidden_functions
                ])
                security_report['security_score'] -= len(forbidden_functions) * 15
            
            # Check for dangerous patterns
            dangerous_patterns = self._check_dangerous_patterns(code)
            if dangerous_patterns:
                security_report['dangerous_patterns'] = dangerous_patterns
                security_report['warnings'].extend([
                    f"Potentially dangerous pattern: {pattern}" for pattern in dangerous_patterns
                ])
                security_report['security_score'] -= len(dangerous_patterns) * 10
            
            # AST-based analysis
            try:
                ast_analysis = self._analyze_ast(code)
                security_report['ast_analysis'] = ast_analysis
                
                if ast_analysis.get('has_network_operations'):
                    security_report['issues'].append("Network operations detected in code")
                    security_report['security_score'] -= 30
                
                if ast_analysis.get('has_file_operations'):
                    security_report['issues'].append("File operations detected in code")
                    security_report['security_score'] -= 25
                
                if ast_analysis.get('has_dynamic_execution'):
                    security_report['issues'].append("Dynamic code execution detected")
                    security_report['security_score'] -= 40
                    
            except SyntaxError as e:
                security_report['issues'].append(f"Syntax error in code: {e}")
                security_report['security_score'] -= 50
            
            # Ensure score doesn't go below 0
            security_report['security_score'] = max(0.0, security_report['security_score'])
            
            logger.info(f"Security analysis completed, score: {security_report['security_score']:.1f}")
            return security_report
            
        except Exception as e:
            logger.error(f"Error analyzing code security: {e}")
            return {
                'security_score': 0.0,
                'issues': [f"Security analysis failed: {e}"],
                'warnings': [],
                'forbidden_imports': [],
                'forbidden_functions': [],
                'dangerous_patterns': [],
                'ast_analysis': {}
            }
    
    def _check_imports(self, code: str) -> List[str]:
        """Check for forbidden imports in code."""
        
        forbidden_found = []
        
        # Check import statements
        import_patterns = [
            r'import\s+(\w+)',
            r'from\s+(\w+)\s+import',
        ]
        
        for pattern in import_patterns:
            matches = re.finditer(pattern, code)
            for match in matches:
                module_name = match.group(1)
                if module_name in self.forbidden_imports:
                    forbidden_found.append(module_name)
        
        return list(set(forbidden_found))
    
    def _check_function_calls(self, code: str) -> List[str]:
        """Check for forbidden function calls in code."""
        
        forbidden_found = []
        
        # Check function calls
        function_pattern = r'(\w+)\s*\('
        matches = re.finditer(function_pattern, code)
        
        for match in matches:
            function_name = match.group(1)
            if function_name in self.forbidden_functions:
                forbidden_found.append(function_name)
        
        return list(set(forbidden_found))
    
    def _check_dangerous_patterns(self, code: str) -> List[str]:
        """Check for dangerous patterns in code."""
        
        patterns_found = []
        
        for pattern in self.dangerous_patterns:
            if re.search(pattern, code):
                patterns_found.append(pattern)
        
        return patterns_found
    
    def _analyze_ast(self, code: str) -> Dict[str, Any]:
        """Perform AST-based security analysis."""
        
        try:
            tree = ast.parse(code)
            analyzer = ASTSecurityAnalyzer()
            analyzer.visit(tree)
            
            return {
                'has_network_operations': analyzer.has_network_operations,
                'has_file_operations': analyzer.has_file_operations,
                'has_dynamic_execution': analyzer.has_dynamic_execution,
                'suspicious_attributes': analyzer.suspicious_attributes,
                'function_calls': analyzer.function_calls,
                'imports': analyzer.imports
            }
            
        except Exception as e:
            logger.error(f"AST analysis failed: {e}")
            return {}


class ASTSecurityAnalyzer(ast.NodeVisitor):
    """AST visitor for security analysis."""
    
    def __init__(self):
        self.has_network_operations = False
        self.has_file_operations = False
        self.has_dynamic_execution = False
        self.suspicious_attributes = []
        self.function_calls = []
        self.imports = []
    
    def visit_Import(self, node):
        """Visit import statements."""
        for alias in node.names:
            self.imports.append(alias.name)
        self.generic_visit(node)
    
    def visit_ImportFrom(self, node):
        """Visit from...import statements."""
        if node.module:
            self.imports.append(node.module)
        self.generic_visit(node)
    
    def visit_Call(self, node):
        """Visit function calls."""
        # Check for dangerous function calls
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            self.function_calls.append(func_name)
            
            if func_name in ['exec', 'eval', 'compile']:
                self.has_dynamic_execution = True
            elif func_name in ['open', 'file']:
                self.has_file_operations = True
        
        elif isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name):
                attr_name = node.func.attr
                
                if attr_name in ['system', 'popen', 'spawn']:
                    self.has_network_operations = True
                elif attr_name in ['open', 'remove', 'unlink']:
                    self.has_file_operations = True
        
        self.generic_visit(node)
    
    def visit_Attribute(self, node):
        """Visit attribute access."""
        if node.attr.startswith('__') and node.attr.endswith('__'):
            self.suspicious_attributes.append(node.attr)
        self.generic_visit(node)


class PluginValidator:
    """Main plugin validator that coordinates all validation checks."""
    
    def __init__(self, min_security_score: float = 80.0):
        """
        Initialize plugin validator.
        
        Args:
            min_security_score: Minimum security score required for validation
        """
        self.min_security_score = min_security_score
        self.security_checker = SecurityChecker()
        
        # Validation rules
        self.max_code_length = 10000  # Maximum lines of code
        self.required_functions = ['initialize', 'execute']  # Required plugin functions
        self.max_execution_time = 30  # Maximum execution time in seconds
        
        logger.info(f"PluginValidator initialized with min security score: {min_security_score}")
    
    def validate_plugin(self, plugin_code: str, plugin_metadata: Dict[str, Any]) -> ValidationResult:
        """
        Perform comprehensive plugin validation.
        
        Args:
            plugin_code: The plugin source code
            plugin_metadata: Plugin metadata (name, version, description, etc.)
        
        Returns:
            ValidationResult object
        """
        try:
            issues = []
            warnings = []
            is_valid = True
            
            # Calculate code hash
            code_hash = hashlib.sha256(plugin_code.encode()).hexdigest()
            
            # Basic validation checks
            basic_validation = self._validate_basic_requirements(plugin_code, plugin_metadata)
            if not basic_validation['is_valid']:
                issues.extend(basic_validation['issues'])
                is_valid = False
            warnings.extend(basic_validation['warnings'])
            
            # Security analysis
            security_analysis = self.security_checker.analyze_code_security(plugin_code)
            security_score = security_analysis['security_score']
            
            if security_score < self.min_security_score:
                issues.append(f"Security score {security_score:.1f} below minimum {self.min_security_score}")
                is_valid = False
            
            issues.extend(security_analysis['issues'])
            warnings.extend(security_analysis['warnings'])
            
            # Structure validation
            structure_validation = self._validate_plugin_structure(plugin_code)
            if not structure_validation['is_valid']:
                issues.extend(structure_validation['issues'])
                is_valid = False
            warnings.extend(structure_validation['warnings'])
            
            # Resource usage validation
            resource_validation = self._validate_resource_usage(plugin_code)
            if not resource_validation['is_valid']:
                issues.extend(resource_validation['issues'])
                is_valid = False
            warnings.extend(resource_validation['warnings'])
            
            result = ValidationResult(
                is_valid=is_valid,
                security_score=security_score,
                issues=issues,
                warnings=warnings,
                code_hash=code_hash,
                validated_at=str(datetime.now())
            )
            
            logger.info(
                f"Plugin validation completed: valid={is_valid}, "
                f"security_score={security_score:.1f}, "
                f"issues={len(issues)}, warnings={len(warnings)}"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Plugin validation failed: {e}")
            return ValidationResult(
                is_valid=False,
                security_score=0.0,
                issues=[f"Validation error: {e}"],
                warnings=[],
                code_hash="",
                validated_at=str(datetime.now())
            )
    
    def _validate_basic_requirements(
        self, 
        plugin_code: str, 
        plugin_metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate basic plugin requirements."""
        
        issues = []
        warnings = []
        is_valid = True
        
        # Check code length
        if len(plugin_code) > self.max_code_length:
            issues.append(f"Plugin code exceeds maximum length of {self.max_code_length} characters")
            is_valid = False
        
        # Check metadata
        required_metadata = ['name', 'version', 'description']
        for field in required_metadata:
            if field not in plugin_metadata:
                issues.append(f"Missing required metadata field: {field}")
                is_valid = False
        
        # Check plugin name
        plugin_name = plugin_metadata.get('name', '')
        if not re.match(r'^[a-zA-Z][a-zA-Z0-9_]*$', plugin_name):
            issues.append("Plugin name must start with letter and contain only letters, numbers, and underscores")
            is_valid = False
        
        # Check version format
        version = plugin_metadata.get('version', '')
        if not re.match(r'^\d+\.\d+\.\d+$', version):
            warnings.append("Version should follow semantic versioning (e.g., 1.0.0)")
        
        # Check for syntax errors
        try:
            ast.parse(plugin_code)
        except SyntaxError as e:
            issues.append(f"Syntax error in plugin code: {e}")
            is_valid = False
        
        return {
            'is_valid': is_valid,
            'issues': issues,
            'warnings': warnings
        }
    
    def _validate_plugin_structure(self, plugin_code: str) -> Dict[str, Any]:
        """Validate plugin structure and required components."""
        
        issues = []
        warnings = []
        is_valid = True
        
        try:
            tree = ast.parse(plugin_code)
            
            # Find function definitions
            functions = []
            classes = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions.append(node.name)
                elif isinstance(node, ast.ClassDef):
                    classes.append(node.name)
            
            # Check for required functions
            for required_func in self.required_functions:
                if required_func not in functions:
                    issues.append(f"Missing required function: {required_func}")
                    is_valid = False
            
            # Check for plugin class (optional but recommended)
            if not classes:
                warnings.append("No classes defined - consider using a plugin class for better organization")
            
            # Check function signatures
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    if node.name == 'execute':
                        # Execute function should take specific parameters
                        if len(node.args.args) < 1:
                            warnings.append("Execute function should accept parameters")
            
        except Exception as e:
            issues.append(f"Structure validation failed: {e}")
            is_valid = False
        
        return {
            'is_valid': is_valid,
            'issues': issues,
            'warnings': warnings
        }
    
    def _validate_resource_usage(self, plugin_code: str) -> Dict[str, Any]:
        """Validate plugin resource usage patterns."""
        
        issues = []
        warnings = []
        is_valid = True
        
        # Check for potential infinite loops
        if re.search(r'while\s+True\s*:', plugin_code):
            warnings.append("Detected 'while True' loop - ensure proper exit conditions")
        
        # Check for potential memory issues
        if 'list(' in plugin_code or 'dict(' in plugin_code:
            if plugin_code.count('append(') > 10:
                warnings.append("Multiple append operations detected - consider memory usage")
        
        # Check for recursive patterns
        if re.search(r'def\s+\w+.*:\s*.*\w+\(.*\)', plugin_code):
            warnings.append("Potential recursion detected - ensure proper termination")
        
        # Check for large data structures
        if re.search(r'\[\s*.*\s*\]\s*\*\s*\d{4,}', plugin_code):
            warnings.append("Large list multiplication detected - consider memory implications")
        
        return {
            'is_valid': is_valid,
            'issues': issues,
            'warnings': warnings
        }
    
    def validate_plugin_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Validate plugin metadata independently."""
        
        issues = []
        warnings = []
        is_valid = True
        
        # Required fields
        required_fields = ['name', 'version', 'description', 'author']
        for field in required_fields:
            if field not in metadata:
                issues.append(f"Missing required metadata field: {field}")
                is_valid = False
        
        # Optional but recommended fields
        recommended_fields = ['dependencies', 'performance_impact', 'category']
        for field in recommended_fields:
            if field not in metadata:
                warnings.append(f"Consider adding {field} field to metadata")
        
        # Validate specific fields
        if 'dependencies' in metadata:
            deps = metadata['dependencies']
            if not isinstance(deps, list):
                issues.append("Dependencies should be a list")
                is_valid = False
        
        if 'performance_impact' in metadata:
            impact = metadata['performance_impact']
            if impact not in ['low', 'medium', 'high']:
                warnings.append("Performance impact should be 'low', 'medium', or 'high'")
        
        return {
            'is_valid': is_valid,
            'issues': issues,
            'warnings': warnings
        }