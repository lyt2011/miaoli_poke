from ncatbot.plugin		import NcatBotPlugin
from ncatbot.core		import registrar
from ncatbot.event.qq	import PokeNotifyEvent

from pathlib	import Path

from .core	import DataWeight
from .utils	import is_from_group, easier_send

import os
import random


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
		
		self.reply_weight: DataWeight = None
	
	def choice_reply(self) -> str:
		
		"""
		通过 self.reply_weight 与 random.choices 获取回复
		仅检查当前是否初始化 不检查是否有数据可用
		这是设计 不是bug喵
		"""
		
		if not isinstance(self.reply_weight, DataWeight):
			raise RuntimeError(f"未初始化")
		
		data	= self.reply_weight.data
		weights	= self.reply_weight.weights
		
		return random.choices(data, weights=weights, k=1)[0]
	
	async def on_load(self) -> None:
		
		# NOTE: 这里看实际需求将其转为可重复使用的函数 而不是 on_load 单次加载
		
		encoding	= self.config.get("encoding", "utf-8")
		weight_path	= self.config.get("weight_file", _DEFAULT_WEIGHT_FILE_PATH)
		
		self.logger.info(f"权重文件路径: {weight_path}")
		
		if not os.path.isfile(weight_path):
			raise RuntimeError(f"权重文件不存在")
		
		self.reply_weight = DataWeight.from_file(weight_path, encoding=encoding)
		
		if len(self.reply_weight):
			self.reply_weight.normalize()
		
		self.logger.info(f"权重加载成功: {len(self.reply_weight)} 个")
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
		chat_id		= event.group_id if is_from_group else event.user_id
		
		await easier_send(
			ncatbot_api	= self.api,
			chat_id		= chat_id,
			message		= self.choice_reply(),
			to_group	= from_group
		)
		
		return None