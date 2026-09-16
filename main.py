from ncatbot.plugin		import NcatBotPlugin
from ncatbot.core		import registrar
from ncatbot.event.qq	import PokeNotifyEvent

from pathlib	import Path
from typing		import Dict, List

from .utils	import is_from_group, easier_send

import os
import random
import json


PLUGIN_NAME	= "喵璃の戳一戳回应"
SCRIPT_DIR	= Path(__file__).resolve().parent

_DEFAULT_WEIGHT_FILE_PATH = SCRIPT_DIR / "data" / "weight.json"


class MiaoLiPoke(NcatBotPlugin):
	
	"""
	随机戳一戳回复插件
	基于权重进行工作
	"""
	
	def __init__(self, *args, **kwargs) -> None:
		
		super().__init__(*args, **kwargs)
		
		self.reply_weight: Dict[str, float] = {}
	
	def choice_reply(self, n: int = 1) -> List[str]:
		
		"""
		通过 self.reply_weight 与 random.choices 获取 n 个回复
		不检查是否有数据可用 这是设计 不是bug喵
		"""
		
		data	= list(self.reply_weight.keys())
		weights	= list(self.reply_weight.values())
		
		return random.choices(data, weights=weights, k=n)
	
	def load_weight(self, path: str, encoding: str = "utf-8") -> Dict[str, float]:
	
		"""
		接受一个 path 与一个 可选的encoding
		会校验路径是否存在 不存在抛出 FileNotFoundError
		存在则使用 json.loads 加载并返回字典
		"""
		
		self.logger.debug(f"path -> {path}")
		
		if not os.path.isfile(path):
			raise FileNotFoundError(f"权重文件不存在")
		
		weight_json = Path(path).read_text(encoding=encoding)
		weight_dict	= json.loads(weight_json)
		
		return weight_dict
	
	async def on_load(self) -> None:
		
		encoding	= self.config.get("encoding", "utf-8")
		weight_path	= self.config.get("weight_file", _DEFAULT_WEIGHT_FILE_PATH)
		
		self.reply_weight = self.load_weight(weight_path, encoding=encoding)
		
		if self.reply_weight:
			self.logger.info(f"权重加载成功: {len(self.reply_weight)} 个")
		
		else:
			self.logger.warning(f"无权重 可能导致运行时错误")
		
		self.logger.info(f"{PLUGIN_NAME} 已加载")
	
	async def on_close(self) -> None:
		self.logger.info(f"{PLUGIN_NAME} 已卸载")
	
	@registrar.qq.on_poke()
	async def on_poke(self, event: PokeNotifyEvent) -> None:
		
		if not len(self.reply_weight):
			self.logger.warning(f"无戳一戳回复可用 跳过")
			return
		
		if str(getattr(event.data, "target_id", "")) != str(event.self_id):
			self.logger.info(f"戳一戳目标非机器人 跳过")
			return
		
		from_group	= is_from_group(event)
		chat_id		= event.group_id if from_group else event.user_id
		
		replies	= set(self.choice_reply(n=10)) # TODO: 将n改为从配置文件读取
		reply	= random.choice(tuple(replies))
		
		await easier_send(
			ncatbot_api	= self.api,
			chat_id		= chat_id,
			message		= reply,
			to_group	= from_group
		)
		
		return None