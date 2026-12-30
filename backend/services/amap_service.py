import os
import logging
import httpx
from typing import Optional, Tuple

logger = logging.getLogger("dispatchone.amap")

# 高德开放平台 Web 服务 Key (支持从环境变量配置)
AMAP_KEY = os.getenv("AMAP_KEY", "mock_key_for_dev")

# 本地地址缓存，避免重复调用高德付费接口（老客户零成本）
ADDRESS_CACHE = {
    "经三路15号 鑫苑广场": (113.691234, 34.795412),
    "十八里河木材工业园B区": (113.682311, 34.718952),
    "十八里河木材工业园B区2号": (113.682311, 34.718952),
    "裕达国贸写字楼": (113.604122, 34.748123),
    "中原路裕达写字楼": (113.604122, 34.748123),
    "师范学院东门大张超市": (113.621512, 34.756214),
    "洛阳师范学院东门商贸街101号": (113.621512, 34.756214),
}

class AmapService:

    @staticmethod
    async def geocode(address: str, city: Optional[str] = "郑州") -> Tuple[float, float, str]:
        """
        根据地址获取高德经纬度坐标 (经度 lng, 纬度 lat, 标准地址)
        具有本地缓存策略，老客户地址优先走缓存，极省调用费用
        """
        # 1. 优先查本地缓存
        clean_addr = address.strip()
        if clean_addr in ADDRESS_CACHE:
            lng, lat = ADDRESS_CACHE[clean_addr]
            return lng, lat, clean_addr

        # 2. 调用高德开放平台地理编码 API
        url = "https://restapi.amap.com/v3/geocode/geo"
        params = {"key": AMAP_KEY, "address": clean_addr}
        if city:
            params["city"] = city

        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(url, params=params)
                data = resp.json()
                if data.get("status") == "1" and data.get("geocodes"):
                    location = data["geocodes"][0]["location"] # "lng,lat"
                    formatted = data["geocodes"][0].get("formatted_address", clean_addr)
                    lng_str, lat_str = location.split(",")
                    lng, lat = float(lng_str), float(lat_str)
                    ADDRESS_CACHE[clean_addr] = (lng, lat)
                    return lng, lat, formatted
        except Exception as e:
            logger.warning(f"Amap API call failed for '{clean_addr}': {e}. Using estimated coordinates.")

        # 兜底返回默认城市坐标
        default_coords = (113.665412, 34.757975)
        return default_coords[0], default_coords[1], clean_addr

    @staticmethod
    async def driving_route(points):
        """Return an AMap driving route for an ordered list of (lng, lat) points."""
        if len(points) < 2:
            return {"status": "FALLBACK", "distance_km": 0.0, "duration_min": 0, "polyline": []}
        if AMAP_KEY == "mock_key_for_dev":
            return {"status": "FALLBACK", "distance_km": 0.0, "duration_min": 0, "polyline": [[lng, lat] for lng, lat in points]}
        origin = f"{points[0][0]},{points[0][1]}"
        destination = f"{points[-1][0]},{points[-1][1]}"
        waypoints = "|".join(f"{lng},{lat}" for lng, lat in points[1:-1])
        params = {"key": AMAP_KEY, "origin": origin, "destination": destination, "extensions": "all", "strategy": 10}
        if waypoints:
            params["waypoints"] = waypoints
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                response = await client.get("https://restapi.amap.com/v3/direction/driving", params=params)
                data = response.json()
                path = (data.get("route", {}).get("paths") or [None])[0]
                if data.get("status") == "1" and path:
                    polyline = []
                    for segment in path.get("steps", []):
                        for pair in str(segment.get("polyline", "")).split(";"):
                            if "," in pair:
                                lng, lat = pair.split(",", 1)
                                polyline.append([float(lng), float(lat)])
                    return {"status": "AMAP", "distance_km": round(float(path.get("distance", 0)) / 1000, 2), "duration_min": round(float(path.get("duration", 0)) / 60), "polyline": polyline}
        except Exception as exc:
            logger.warning("AMap route request failed: %s", exc)
        return {"status": "FALLBACK", "distance_km": 0.0, "duration_min": 0, "polyline": [[lng, lat] for lng, lat in points]}
