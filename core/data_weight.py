from ncatbot.utils	import get_log

from typing		import Dict, List, Self
from pathlib	import Path

import json


LOGGER = get_log("Weight")


class DataWeight:
	
	"""数据权重实例 封装复杂操作为函数"""
	
	def __init__(self, weight: Dict[str, float]) -> None:
		
		self._weight_dict: Dict[str, float] = dict(weight)
		
		self._is_normalized: bool = False
	
	def __len__(self) -> int:
		return len(self._weight_dict)
	
	@property
	def data(self) -> List[str]:
		return list(self._weight_dict.keys())
	
	@property
	def weights(self) -> List[float]:
		return list(self._weight_dict.values())
	
	def normalize(self) -> None:
		
		"""
		将权重归一化
		
		注意: random.choices 内部会自动归一化
		因此本方法并非必须调用 仅作辅助/校验用途
		"""
		
		# 已归一化则跳过
		if self._is_normalized:
			return None
		
		total_weight = sum(self._weight_dict.values())
		
		if total_weight <= 0:
			raise ValueError(f"权重总和必须为正数 当前: {total_weight}")
		
		self._weight_dict = {
			data: weight / total_weight
			for data, weight in self._weight_dict.items()
		}
		
		self._is_normalized = True
		
		return None
	
	@classmethod
	def from_file(cls, path: str, encoding: str = "utf-8") -> Self:
		
		"""
		将 path 作为路径
		从该路径读取 json 权重
		并通过 json.loads 将其转为字典
		然后实例化自身
		"""
		
		weight_json = Path(path).read_text(encoding=encoding)
		weight_dict	= json.loads(weight_json)
		
		if not weight_dict:
			LOGGER.warning(f"权重文件为空: {weight_dict}") # 抛出警告但不拦截
		
		return cls(weight=weight_dict)
