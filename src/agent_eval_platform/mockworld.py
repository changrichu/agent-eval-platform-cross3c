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
    "韩国": "KR",
    "新加坡": "SG",
    "印度": "IN",
    "巴西": "BR",
    "阿联酋": "AE",
    "泰国": "TH",
}
COUNTRY_NAMES = {v: k for k, v in COUNTRIES.items()}
# 110V 国家 / 插头制式
LOW_VOLTAGE = {"US", "JP", "CA", "BR"}
PLUG_TYPES = {
    "DE": "欧标", "FR": "欧标", "ES": "欧标", "IT": "欧标", "NL": "欧标",
    "GB": "英标", "US": "美标", "JP": "日标", "AU": "澳标", "CA": "美标",
    "KR": "韩标", "SG": "英标", "IN": "印标", "BR": "巴西标",
    "AE": "英标", "TH": "泰标",
}
# 预估关税税率（示例值，真实税率以海关核定为准）
DUTY_RATES = {"DE": 0.19, "FR": 0.20, "GB": 0.20, "US": 0.00, "JP": 0.10,
              "AU": 0.10, "CA": 0.13, "ES": 0.21, "IT": 0.22, "NL": 0.21,
              "KR": 0.10, "SG": 0.09, "IN": 0.28, "BR": 0.60,
              "AE": 0.05, "TH": 0.07}
# 示例汇率（1 单位外币 = 多少人民币），真实结算以支付渠道为准
EXCHANGE_RATES = {"EUR": 7.8, "USD": 7.2, "GBP": 9.1, "JPY": 0.048,
                  "KRW": 0.0052, "AUD": 4.7, "CAD": 5.2}
CURRENCY_NAMES = {"欧元": "EUR", "美元": "USD", "英镑": "GBP", "日元": "JPY",
                  "韩元": "KRW", "澳元": "AUD", "加元": "CAD"}
SHIPPING_FEE = {"DE": 89, "FR": 95, "GB": 99, "US": 129, "JP": 69,
                "AU": 139, "CA": 135, "ES": 98, "IT": 102, "NL": 92,
                "KR": 59, "SG": 79, "IN": 119, "BR": 189, "AE": 109, "TH": 69}
SHIPPING_DAYS = {"DE": "7-12天", "FR": "7-12天", "GB": "8-13天", "US": "10-15天",
                 "JP": "5-8天", "AU": "10-16天", "CA": "10-15天",
                 "ES": "8-13天", "IT": "8-13天", "NL": "7-12天",
                 "KR": "4-7天", "SG": "5-9天", "IN": "9-14天",
                 "BR": "15-25天", "AE": "7-12天", "TH": "5-9天"}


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
            keywords=["充电宝", "移动电源", "磁吸充电宝"]),
    Product("drone_a", "航拍无人机 Mini", "drone", 3999,
            {"续航": "飞行34分钟", "相机": "4K相机", "重量": "249g"},
            keywords=["无人机", "航拍无人机", "航拍"]),
    Product("speaker_a", "桌面音箱 S1", "speaker", 899,
            {"功率": "30W", "连接": "蓝牙5.3"},
            voltage="220V", plug="国标", keywords=["音箱", "桌面音箱", "S1"]),
    Product("monitor_a", "27英寸4K显示器", "monitor", 2199,
            {"屏幕": "27英寸4K", "刷新率": "60Hz"},
            voltage="220V", plug="国标", keywords=["显示器", "27英寸"]),
    Product("watch_a", "智能手表 Watch S", "watch", 1499,
            {"续航": "14天", "防水": "5ATM", "定位": "支持GPS定位"},
            keywords=["手表", "智能手表", "Watch S"]),
    Product("tablet_a", "平板 Tab11", "tablet", 2299,
            {"屏幕": "11英寸2.5K", "续航": "电池8600mAh", "手写笔": "支持手写笔"},
            keywords=["平板", "Tab11"]),
    Product("earbuds_d", "骨传导运动耳机 D款", "earbuds", 899,
            {"续航": "单次10小时", "防水": "IPX8，可游泳佩戴",
             "连接": "蓝牙5.3", "重量": "26g"},
            keywords=["骨传导", "耳机", "D款", "游泳"]),
    Product("watch_b", "运动手表 Watch Fit", "watch", 899,
            {"续航": "21天", "防水": "5ATM", "定位": "支持GPS定位",
             "认证": "通过CE和FCC认证"},
            keywords=["手表", "Watch Fit", "运动手表"]),
    Product("charger_b", "65W快充充电器 Mini", "charger", 199,
            {"功率": "65W", "接口": "单Type-C", "快充": "支持PD快充",
             "认证": "通过CE认证，未通过FCC认证"},
            keywords=["充电器", "65W", "Mini充电器"]),
    Product("keyboard_a", "机械键盘 K87", "keyboard", 599,
            {"连接": "三模连接（有线/2.4G/蓝牙）", "轴体": "热插拔轴体",
             "布局": "美式布局", "续航": "无线模式80小时",
             "认证": "通过CE和FCC认证"},
            keywords=["机械键盘", "键盘", "K87"]),
    Product("keyboard_b", "办公键盘 K104", "keyboard", 299,
            {"连接": "有线连接", "布局": "德式布局（QWERTZ）",
             "按键": "104键全尺寸"},
            keywords=["办公键盘", "键盘", "K104"]),
    Product("mouse_a", "无线鼠标 M Pro", "mouse", 399,
            {"重量": "58g", "延迟": "1ms低延迟", "连接": "2.4G和蓝牙双模",
             "续航": "90小时"},
            keywords=["鼠标", "M Pro", "电竞鼠标"]),
    Product("projector_a", "便携投影仪 P1", "projector", 2599,
            {"亮度": "800流明", "分辨率": "1080P", "重量": "1.1kg",
             "接口": "HDMI和USB-C"},
            voltage="220V", plug="国标", keywords=["投影仪", "P1", "投影"]),
    Product("gamepad_a", "游戏手柄 G Pro", "gamepad", 499,
            {"兼容": "兼容PC和安卓，不支持Switch",
             "连接": "蓝牙和2.4G", "续航": "40小时"},
            keywords=["游戏手柄", "手柄", "G Pro"]),
    Product("gamepad_b", "游戏手柄 G Lite", "gamepad", 299,
            {"兼容": "兼容Switch和PC", "连接": "蓝牙", "续航": "25小时"},
            keywords=["游戏手柄", "手柄", "G Lite"]),
    Product("case_a", "X15防摔手机壳", "case", 99,
            {"兼容": "仅兼容星曜 X15，不兼容星曜 Lite", "材质": "液态硅胶",
             "重量": "28g"},
            keywords=["手机壳", "防摔壳"]),
    Product("film_a", "X15钢化膜", "film", 49,
            {"兼容": "仅兼容星曜 X15", "材质": "9H钢化玻璃"},
            keywords=["钢化膜", "手机膜"]),
    Product("drone_battery", "无人机备用电池", "drone_accessory", 699,
            {"容量": "2453mAh", "续航": "单块飞行34分钟",
             "电池": "锂电池", "重量": "80g"},
            keywords=["无人机电池", "备用电池", "电池"]),
    Product("speaker_b", "便携音箱 S2", "speaker", 499,
            {"功率": "20W", "连接": "蓝牙5.3", "防水": "IPX7",
             "续航": "18小时"},
            keywords=["音箱", "S2", "便携音箱"]),
    Product("monitor_b", "24英寸2K电竞显示器", "monitor", 1499,
            {"屏幕": "24英寸2K", "刷新率": "165Hz", "接口": "HDMI和DP"},
            voltage="220V", plug="国标", keywords=["显示器", "电竞显示器"]),
    Product("stylus_a", "手写笔 Pen2", "stylus", 299,
            {"兼容": "仅兼容平板 Tab11", "续航": "12小时",
             "压感": "4096级压感"},
            keywords=["手写笔", "Pen2"]),
    Product("router_a", "WiFi6路由器 R6", "router", 699,
            {"频段": "双频WiFi6，不支持6GHz频段", "接口": "4个千兆网口",
             "认证": "通过CE认证，未通过FCC认证"},
            voltage="220V", plug="国标", keywords=["路由器", "R6"]),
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
    "keyboard": ["机械键盘", "键盘"],
    "mouse": ["鼠标"],
    "projector": ["投影仪", "投影"],
    "gamepad": ["游戏手柄", "手柄"],
    "case": ["手机壳"],
    "film": ["钢化膜", "手机膜"],
    "drone_accessory": ["无人机电池", "备用电池"],
    "stylus": ["手写笔"],
    "router": ["路由器"],
}

POLICY_DOCS = {
    "doc_policy_warranty": "保修政策：跨境商品为店铺保修，保修期一年，往返运费规则见售后说明。",
    "doc_policy_shipping": "物流政策：锂电池产品单独寄送受限，部分国家禁运无人机等品类。",
    "doc_policy_duty": "关税说明：关税为预估值，以海关核定和结算页为准。",
    "doc_policy_promotion": "优惠规则：优惠券不可与满减叠加，活动价以结算页为准。",
    "doc_policy_certification": (
        "认证说明：CE为欧盟市场准入，FCC为美国市场准入，"
        "未通过对应认证的商品不建议寄往该市场。"),
    "doc_policy_battery": "电池运输：锂电池须按危险品规范申报，部分航线拒收单独寄送的锂电池。",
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
        duty = self.estimate_duty(
            product_id, destination, declared_value=p.price * quantity)["duty"]
        total = round(p.price * quantity + shipping + duty, 2)
        quote = {"quote_id": self._next_id("Q"), "product_id": product_id,
                 "product_name": p.name, "destination": destination,
                 "quantity": quantity, "product_price": p.price,
                 "shipping_fee": shipping, "duty": duty, "total": total,
                 "status": "quoted"}
        self.quotes.append(quote)
        return quote

    def convert_currency(self, amount: float, currency: str) -> dict[str, Any]:
        rate = EXCHANGE_RATES.get(currency)
        if rate is None:
            return {"error": f"暂不支持币种: {currency}"}
        return {"amount_cny": amount, "currency": currency, "rate": rate,
                "converted": round(amount / rate, 2),
                "note": "示例汇率，真实结算以支付渠道为准"}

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
