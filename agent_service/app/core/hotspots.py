import json
import random
import logging
from pathlib import Path
from typing import List, Dict
from app.config import settings

logger = logging.getLogger("agent_service")


class HotspotsLoader:
    """热点加载器"""

    def __init__(self):
        self.hotspots_file = Path(settings.hotspots_file)
        self.hotspots = {}

    def load(self) -> Dict[str, List[str]]:
        """加载热点数据"""
        if not self.hotspots_file.exists():
            logger.warning(f"⚠️  热点文件不存在: {self.hotspots_file}")
            return {}

        try:
            with open(self.hotspots_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.hotspots = data.get("hotspots", {})
                logger.info(f"✓ 加载了 {len(self.hotspots)} 个类别的热点")
                for category, topics in self.hotspots.items():
                    logger.info(f"  - {category}: {len(topics)} 个热点")
                return self.hotspots
        except Exception as e:
            logger.error(f"✗ 加载热点文件失败: {e}")
            return {}

    def get_all_hotspots(self) -> List[Dict]:
        """
        获取所有热点

        返回: [{"category": "科技", "topic": "人工智能与未来就业"}, ...]
        """
        all_hotspots = []
        logger.debug(f"self.hotspots 有 {len(self.hotspots)} 个类别")
        for category, topics in self.hotspots.items():
            logger.debug(f"处理类别 {category}，有 {len(topics)} 个热点")
            for topic in topics:
                all_hotspots.append({
                    "category": category,
                    "topic": topic
                })
        logger.info(f"get_all_hotspots() 返回 {len(all_hotspots)} 个热点")
        return all_hotspots

    def get_hotspots_by_category(self, category: str) -> List[Dict]:
        """
        获取指定类别的热点

        返回: [{"category": "科技", "topic": "人工智能与未来就业"}, ...]
        """
        if category not in self.hotspots:
            return []

        return [
            {"category": category, "topic": topic}
            for topic in self.hotspots[category]
        ]

    def get_categories(self) -> List[str]:
        """获取所有类别"""
        return list(self.hotspots.keys())

    def shuffle_hotspots(self) -> List[Dict]:
        """
        随机打乱所有热点

        返回: [{"category": "科技", "topic": "人工智能与未来就业"}, ...]
        """
        all_hotspots = self.get_all_hotspots()
        random.shuffle(all_hotspots)
        return all_hotspots


# 全局单例
hotspots_loader = HotspotsLoader()
