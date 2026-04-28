import importlib
import inspect
from typing import Dict, List, Any, Callable, Optional, Tuple
from GGanalysis.basic_models import GachaModel, CommonGachaModel
from GGanalysis.distribution_1d import FiniteDist

GAME_NAMES = {
    'genshin_impact': '原神',
    'arknights': '明日方舟',
    'honkai_star_rail': '崩坏：星穹铁道',
    'wuthering_waves': '鸣潮',
    'zenless_zone_zero': '绝区零',
    'reverse_1999': '重返未来：1999',
    'blue_archive': '蔚蓝档案',
    'girls_frontline2_exilium': '少女前线2：追放',
    'alchemy_stars': '光隙解语',
    'azur_lane': '碧蓝航线',
    'arknights_endfield': '明日方舟：终末地',
    'honkai_impact_3rd_v2': '崩坏3 v2',
}

MODEL_DISPLAY_NAMES = {
    'common_5star': '普通5星',
    'common_4star': '普通4星',
    'common_6star': '普通6星',
    'common_elite': '精英人形',
    'common_common': '标准人形',
    'up_5star_character': 'UP五星角色',
    'up_5star_weapon': 'UP五星武器',
    'up_4star_character': 'UP四星角色',
    'up_4star_weapon': 'UP四星武器',
    'up_4star_specific_character': '特定UP四星角色',
    'up_4star_specific_weapon': '特定UP四星武器',
    'up_5star_ep_weapon': '定轨UP五星武器',
    'classic_up_5star_ep_weapon': '旧版定轨UP五星武器',
    'classic_up_5star_specific_weapon': '不定轨特定UP五星武器',
    'classic_stander_5star_character_in_up': 'UP池特定常驻五星角色(旧版)',
    'classic_stander_5star_weapon_in_up': 'UP池特定常驻五星武器(旧版)',
    'classic_up_5star_character': '旧版UP五星角色',
    'pick_up_5star_character': '独家重映UP角色',
    'pick_up_5star_weapon': '独家重映UP武器',
    'up_6star': 'UP6星',
    'up_elite': 'UP精英',
    'up_elite_weapon': 'UP精英武器',
    'up_common_character': 'UP标准角色',
    'up_common_weapon': 'UP标准武器',
    'up_common_specific_character': '特定UP标准角色',
    'up_common_specific_weapon': '特定UP标准武器',
    'single_up_6star': '单UP6星(旧版)',
    'single_up_6star_old': '单UP6星(旧版)',
    'dual_up_specific_6star': '双UP特定6星',
    'dual_up_specific_6star_old': '双UP特定6星(旧版)',
    'new_first_dual_up_specific_6star': '新双UP首个特定6星',
    'limited_up_6star': '限定UP6星',
    'limited_both_up_6star': '同时获取双限定6星',
    'specific_up_5star': '特定UP5星',
    'specific_stander_6star': '常驻特定6星',
    'dual_up_both_6star': '同时获取双UP6星',
    'triple_pool_6star': '三池选一6星',
    'both_up_5star': '同时获取双UP5星',
    'stander_charactor_collection': '常驻角色收集',
    'up_3star': 'UP3星',
    'up_2star': 'UP2星',
    'common_5star_weapon': '普通五星武器',
    'common_4star_weapon': '普通四星武器',
    'weapon_elite': '精英武器',
    'weapon_common': '标准武器',
    'common_3star': '普通3星',
    'common_2star': '普通2星',
    'bangboo_5star': '邦布5星',
    'bangboo_4star': '邦布4星',
}

class ModelInfo:
    def __init__(self, 
                 name: str, 
                 display_name: str,
                 model: Any,
                 game_module: str,
                 game_name: str):
        self.name = name
        self.display_name = display_name
        self.model = model
        self.game_module = game_module
        self.game_name = game_name
        self.parameters = self._analyze_parameters()
    
    def _analyze_parameters(self) -> List[Dict[str, Any]]:
        params = []
        
        if hasattr(self.model, '__call__'):
            sig = None
            try:
                if isinstance(self.model, type):
                    sig = inspect.signature(self.model.__call__)
                else:
                    sig = inspect.signature(self.model.__call__)
            except (ValueError, TypeError):
                pass
            
            if sig:
                for param_name, param in sig.parameters.items():
                    if param_name == 'self':
                        continue
                    
                    param_info = {
                        'name': param_name,
                        'type': int,
                        'default': 0,
                        'required': False
                    }
                    
                    if param.default != inspect.Parameter.empty:
                        param_info['default'] = param.default
                        param_info['required'] = False
                    else:
                        param_info['required'] = True
                    
                    if param_name == 'item_num':
                        param_info['display_name'] = '获取数量'
                        param_info['min'] = 1
                        param_info['max'] = 10
                    elif param_name == 'item_pity':
                        param_info['display_name'] = '道具保底进度'
                        param_info['min'] = 0
                        param_info['max'] = 200
                    elif param_name == 'up_pity':
                        param_info['display_name'] = 'UP保底进度'
                        param_info['min'] = 0
                        param_info['max'] = 2
                    elif param_name == 'multi_dist':
                        param_info['display_name'] = '返回多分布'
                        param_info['type'] = bool
                    elif param_name == 'fate_point':
                        param_info['display_name'] = '命定值'
                        param_info['min'] = 0
                        param_info['max'] = 2
                    elif param_name == 'cr_counter':
                        param_info['display_name'] = '捕获明光计数器'
                        param_info['min'] = 0
                        param_info['max'] = 3
                    elif param_name == 'type_pity':
                        param_info['display_name'] = '类型保底进度'
                        param_info['min'] = 0
                        param_info['max'] = 300
                    elif param_name == 'ep_pity':
                        param_info['display_name'] = '命定值保底'
                        param_info['min'] = 0
                        param_info['max'] = 1
                    elif param_name == 'first_ten_discount':
                        param_info['display_name'] = '首次十连折扣'
                        param_info['type'] = bool
                    elif param_name == 'initial_types':
                        param_info['display_name'] = '已拥有类型数'
                        param_info['min'] = 0
                        param_info['max'] = 20
                    elif param_name == 'target_types':
                        param_info['display_name'] = '目标类型数'
                        param_info['min'] = 0
                        param_info['max'] = 20
                    else:
                        param_info['display_name'] = param_name
                        param_info['min'] = 0
                        param_info['max'] = 100
                    
                    params.append(param_info)
        
        return params
    
    def calculate(self, **kwargs) -> FiniteDist:
        return self.model(**kwargs)
    
    def __str__(self) -> str:
        return f"{self.display_name} ({self.game_name})"

class ModelManager:
    def __init__(self):
        self.games: Dict[str, str] = {}
        self.models: Dict[str, Dict[str, ModelInfo]] = {}
        self._load_all_games()
    
    def _load_all_games(self):
        for game_module, game_name in GAME_NAMES.items():
            try:
                module = importlib.import_module(f'GGanalysis.games.{game_module}')
                self.games[game_module] = game_name
                self.models[game_module] = {}
                
                for name in dir(module):
                    if name.startswith('_'):
                        continue
                    
                    obj = getattr(module, name)
                    
                    if isinstance(obj, GachaModel) or (callable(obj) and not inspect.isclass(obj)):
                        display_name = MODEL_DISPLAY_NAMES.get(name, name)
                        
                        model_info = ModelInfo(
                            name=name,
                            display_name=display_name,
                            model=obj,
                            game_module=game_module,
                            game_name=game_name
                        )
                        
                        if model_info.parameters:
                            self.models[game_module][name] = model_info
                            
            except Exception as e:
                print(f"Warning: Failed to load game {game_module}: {e}")
    
    def get_game_list(self) -> List[Tuple[str, str]]:
        return [(module, name) for module, name in self.games.items()]
    
    def get_models_for_game(self, game_module: str) -> List[ModelInfo]:
        if game_module not in self.models:
            return []
        return list(self.models[game_module].values())
    
    def get_model(self, game_module: str, model_name: str) -> Optional[ModelInfo]:
        if game_module not in self.models:
            return None
        return self.models[game_module].get(model_name)
    
    def get_all_models(self) -> List[ModelInfo]:
        all_models = []
        for game_module in self.models:
            all_models.extend(self.models[game_module].values())
        return all_models
    
    def find_model_by_display_name(self, display_name: str) -> Optional[ModelInfo]:
        for game_module in self.models:
            for model_name, model_info in self.models[game_module].items():
                if model_info.display_name == display_name:
                    return model_info
        return None

_model_manager_instance = None

def get_model_manager() -> ModelManager:
    global _model_manager_instance
    if _model_manager_instance is None:
        _model_manager_instance = ModelManager()
    return _model_manager_instance
