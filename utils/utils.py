from ncatbot.event.common	import BaseEvent


def is_from_group(event: BaseEvent) -> bool:
	
	"""
	判断事件是否来自群聊
	
	优先使用 is_group_msg 方法(消息类)
	其次探测 group_id 是否存在(通知类)
	"""
	
	# 优先使用is_group_msg方法
	if (is_group := getattr(event, "is_group_msg", None)) and callable(is_group):
		return is_group()
	
	# 其次探测 group_id 是否存在
	if (group_id := getattr(event, "group_id", None)) and group_id:
		return True
	
	return False
