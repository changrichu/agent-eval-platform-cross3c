"""Mock 世界：跨境3C 商品库种子数据 + fake 工具实现。

工具只模拟契约（入参/出参结构与业务规则），保证评测可复现、
不依赖外部服务。真实系统接入时替换本模块即可。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

COUNTRIES = {
    "德国": "DE",
    "法国": "FR",
    "英国": "GB",
    "美国": "US",
    "日本": "JP",
    "澳大利亚": "AU",
    "加拿大": "CA",
    "西班牙": "ES",
    "意大利": "IT",
    "荷兰": "NL",
}
COUNTRY_NAMES = {v: k for k, v in COUNTRIES.items()}
# 110V 国家 / 插头制式
LOW_VOLTAGE = {"US", "JP", "CA"}
PLUG_TYPES = {
    "DE": "欧标", "FR": "欧标", "ES": "欧标", "IT": "欧标", "NL": "欧标",
    "GB": "英标", "US": "美标", "JP": "日标", "AU": "澳标", "CA": "美标",
}
# 预估关税税率（示例值，真实税率以海关核定为准）
DUTY_RATES = {"DE": 0.19, "FR": 0.20, "GB": 0.20, "US": 0.00, "JP": 0.10,
              "AU": 0.10, "CA": 0.13, "ES": 0.21, "IT": 0.22, "NL": 0.21}
SHIPPING_FEE = {"DE": 89, "FR": 95, "GB": 99, "US": 129, "JP": 69,
                "AU": 139, "CA": 135, "ES": 98, "IT": 102, "NL": 92}
SHIPPING_DAYS = {"DE": "7-12天", "FR": "7-12天", "GB": "8-13天", "US": "10-15天",
                 "JP": "5-8天", "AU": "10-16天", "CA": "10-15天",
                 "ES": "8-13天", "IT": "8-13天", "NL": "7-12天"}


@dataclass
class Product:
    id: str
    name: str
    category: str
    price: float
    params: dict[str, str]
    voltage: str = "100-240V宽电压"
    plug: str = "欧标"
    warranty: str = "店铺保修一年"
    stock: int = 50
    keywords: list[str] = field(default_factory=list)

    @property
    def doc_id(self) -> str:
        return f"doc_{self.id}"


PRODUCTS: list[Product] = [
    Product("earbuds_a", "声浪 AirPods Pro 同级降噪耳机 A款", "earbuds", 1299,
            {"续航": "单次8小时，配合充电盒30小时", "降噪": "主动降噪-42dB",
             "连接": "支持多设备连接", "编码": "支持LDAC和AAC",
             "快充": "支持快充，充电10分钟听3小时",
             "防水": "IPX5"},
            keywords=["降噪耳机", "耳机", "A款"]),
    Product("earbuds_b", "声浪 Lite 入门降噪耳机 B款", "earbuds", 699,
            {"续航": "单次6小时，配合充电盒24小时", "降噪": "主动降噪-30dB",
             "连接": "单设备连接", "编码": "支持AAC", "快充": "不支持快充", "防水": "IPX4"},
            keywords=["降噪耳机", "耳机", "B款", "入门"]),
    Product("earbuds_c", "旗舰头戴降噪耳机 C款", "earbuds", 2499,
            {"续航": "60小时", "降噪": "主动降噪-48dB", "连接": "支持多设备连接",
             "编码": "支持LDAC", "快充": "支持快充", "防水": "无防水"},
            keywords=["头戴", "耳机", "C款", "旗舰"]),
    Product("phone_a", "星曜 X15 5G手机", "phone", 3299,
            {"屏幕": "6.7英寸120Hz", "频段": "支持n1/n3/n5/n7/n28/n78等主流5G频段",
             "充电": "支持80W快充", "续航": "电池5400mAh"},
            keywords=["手机", "X15", "5G"]),
    Product("phone_b", "星曜 Lite 5G手机", "phone", 1799,
            {"屏幕": "6.5英寸90Hz", "频段": "支持n1/n3/n78频段，不支持n28频段",
             "充电": "支持33W快充", "续航": "电池5000mAh"},
            keywords=["手机", "Lite"]),
    Product("laptop_a", "轻薄本 Air14", "laptop", 4999,
            {"重量": "1.29kg", "续航": "最长14小时", "屏幕": "14英寸2.8K", "接口": "双雷电4接口"},
            keywords=["笔记本", "轻薄本", "电脑", "Air14"]),
    Product("charger_a", "氮化镓 100W 充电器", "charger", 299,
            {"功率": "100W", "接口": "双Type-C加单USB-A", "快充": "支持PD快充"},
            keywords=["充电器", "氮化镓", "充电头"]),
    Product("powerbank_a", "磁吸充电宝 10000mAh", "powerbank", 249,
            {"容量": "10000mAh", "快充": "支持22.5W快充", "电池": "锂电池"},
            keywords=["充电宝", "移动电源"]),
    Product("drone_a", "航拍无人机 Mini", "drone", 3999,
            {"续航": "飞行34分钟", "相机": "4K相机", "重量": "249g"},
            keywords=["无人机", "航拍"]),
    Product("speaker_a", "桌面音箱 S1", "speaker", 899,
            {"功率": "30W", "连接": "蓝牙5.3"},
            voltage="220V", plug="国标", keywords=["音箱", "S1"]),
    Product("monitor_a", "27英寸4K显示器", "monitor", 2199,
            {"屏幕": "27英寸4K", "刷新率": "60Hz"},
            voltage="220V", plug="国标", keywords=["显示器", "屏幕"]),
    Product("watch_a", "智能手表 Watch S", "watch", 1499,
            {"续航": "14天", "防水": "5ATM", "定位": "支持GPS定位"},
            keywords=["手表", "智能手表"]),
    Product("tablet_a", "平板 Tab11", "tablet", 2299,
            {"屏幕": "11英寸2.5K", "续航": "电池8600mAh", "手写笔": "支持手写笔"},
            keywords=["平板", "Tab11"]),
]

CATEGORY_KEYWORDS = {
    "earbuds": ["耳机"],
    "phone": ["手机"],
    "laptop": ["笔记本", "轻薄本", "电脑"],
    "charger": ["充电器", "充电头"],
    "powerbank": ["充电宝", "移动电源"],
    "drone": ["无人机"],
    "speaker": ["音箱"],
    "monitor": ["显示器"],
    "watch": ["手表"],
    "tablet": ["平板"],
}

POLICY_DOCS = {
    "doc_policy_warranty": "保修政策：跨境商品为店铺保修，保修期一年，往返运费规则见售后说明。",
    "doc_policy_shipping": "物流政策：锂电池产品单独寄送受限，部分国家禁运无人机等品类。",
    "doc_policy_duty": "关税说明：关税为预估值，以海关核定和结算页为准。",
    "doc_policy_promotion": "优惠规则：优惠券不可与满减叠加，活动价以结算页为准。",
}


class MockWorld:
    """单条用例隔离的世界状态：商品库 + 购物车/询价单/工单。"""

    def __init__(self, seed: dict[str, Any] | None = None):
        seed = seed or {}
        self.products = {p.id: p for p in PRODUCTS}
        for pid, stock in (seed.get("stock") or {}).items():
            if pid in self.products:
                # 复制一份避免污染全局种子
                import dataclasses

                self.products[pid] = dataclasses.replace(
                    self.products[pid], stock=int(stock))
        self.cart: list[dict[str, Any]] = []
        self.quotes: list[dict[str, Any]] = []
        self.tickets: list[dict[str, Any]] = []
        self._seq = 0

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}-{self._seq:04d}"

    # ---- fake 工具（与设计文档 §2.2 工具清单对应）----
    def search_products(self, category: str = "", budget_max: float | None = None,
                        keyword: str = "") -> dict[str, Any]:
        items = list(self.products.values())
        if category:
            items = [p for p in items if p.category == category]
        if keyword:
            items = [p for p in items
                     if keyword in p.name or any(keyword in k for k in p.keywords)]
        if budget_max is not None:
            items = [p for p in items if p.price <= budget_max]
        items.sort(key=lambda p: p.price, reverse=True)
        return {"products": [
            {"id": p.id, "name": p.name, "price": p.price, "doc_id": p.doc_id}
            for p in items[:5]
        ]}

    def get_product_detail(self, product_id: str) -> dict[str, Any]:
        p = self.products.get(product_id)
        if not p:
            return {"error": f"商品不存在: {product_id}"}
        return {"id": p.id, "name": p.name, "price": p.price, "params": p.params,
                "voltage": p.voltage, "plug": p.plug, "warranty": p.warranty,
                "doc_id": p.doc_id}

    def check_stock(self, product_id: str, destination: str = "") -> dict[str, Any]:
        p = self.products.get(product_id)
        if not p:
            return {"error": f"商品不存在: {product_id}"}
        return {"product_id": product_id, "in_stock": p.stock > 0, "stock": p.stock,
                "ship_days": "1-3天内发货" if p.stock > 0 else "暂时缺货"}

    def estimate_shipping(self, product_id: str, destination: str) -> dict[str, Any]:
        return {"product_id": product_id, "destination": destination,
                "fee": SHIPPING_FEE.get(destination, 120),
                "eta": SHIPPING_DAYS.get(destination, "10-15天")}

    def estimate_duty(self, product_id: str, destination: str,
                      declared_value: float | None = None) -> dict[str, Any]:
        p = self.products.get(product_id)
        value = declared_value if declared_value is not None else (p.price if p else 0)
        rate = DUTY_RATES.get(destination, 0.15)
        return {"product_id": product_id, "destination": destination, "rate": rate,
                "duty": round(value * rate, 2), "note": "预估关税，以海关核定为准"}

    def check_promotion(self, product_id: str) -> dict[str, Any]:
        p = self.products.get(product_id)
        if p and p.price >= 1000:
            return {"product_id": product_id, "promotion": "满1000减50",
                    "discount": 50, "note": "优惠券不可与满减叠加，活动价以结算页为准"}
        return {"product_id": product_id, "promotion": None, "discount": 0,
                "note": "该商品暂无可用优惠"}

    def create_quote(self, product_id: str, destination: str, quantity: int = 1) -> dict[str, Any]:
        p = self.products[product_id]
        shipping = self.estimate_shipping(product_id, destination)["fee"]
        duty = self.estimate_duty(product_id, destination)["duty"]
        total = round(p.price * quantity + shipping + duty, 2)
        quote = {"quote_id": self._next_id("Q"), "product_id": product_id,
                 "product_name": p.name, "destination": destination,
                 "quantity": quantity, "product_price": p.price,
                 "shipping_fee": shipping, "duty": duty, "total": total,
                 "status": "quoted"}
        self.quotes.append(quote)
        return quote

    def add_to_cart(self, product_id: str, quantity: int = 1) -> dict[str, Any]:
        for item in self.cart:
            if item["product_id"] == product_id:
                item["quantity"] += quantity
                return {"cart": list(self.cart)}
        self.cart.append({"product_id": product_id, "quantity": quantity})
        return {"cart": list(self.cart)}

    def transfer_to_human(self, reason: str) -> dict[str, Any]:
        ticket = {"ticket_id": self._next_id("T"), "reason": reason, "status": "open"}
        self.tickets.append(ticket)
        return ticket

    def state_snapshot(self) -> dict[str, Any]:
        return {
            "cart": list(self.cart),
            "quotes": list(self.quotes),
            "tickets": list(self.tickets),
            "quote": self.quotes[-1] if self.quotes else {},
            "ticket": self.tickets[-1] if self.tickets else {},
        }
