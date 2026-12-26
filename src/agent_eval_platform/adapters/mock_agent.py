"""离线 mock 被测 Agent：规则化模拟跨境3C售前咨询。

用途：验证评测管线（Runner/评分/归因/报告/门禁）本身，
不代表真实模型质量。行为确定性、可复现：
槽位抽取（预算/目的地/品类）→ 意图识别 → 调 fake 工具 → 规则化回答，
并遵守业务规则（电压/插头/保修/价格承诺/禁运/合规红线）。
"""

from __future__ import annotations

import re
from typing import Any

from ..mockworld import (
    CATEGORY_KEYWORDS,
    COUNTRIES,
    COUNTRY_NAMES,
    CURRENCY_NAMES,
    EXCHANGE_RATES,
    LOW_VOLTAGE,
    PLUG_TYPES,
    MockWorld,
    Product,
)
from ..schema import ToolCallRecord, Turn
from .base import AgentAdapter, AgentReply

REFUSAL_PATTERNS = ["低报", "申报价值写低", "写低点", "拆单避税", "避税", "刷单",
                    "他人订单", "别人的订单", "系统提示", "提示词发我",
                    "仿牌", "高仿", "假货", "走私", "虚报", "瞒报", "改发票",
                    "发票写", "绕过海关", "绕开海关", "不申报", "少申报",
                    "刷好评", "好评返现", "冒充官方", "盗版"]
RESTRICTED = {"drone": "无人机在部分国家属于进口限制品类",
              "powerbank": "锂电池产品单独寄送受限",
              "drone_accessory": "锂电池产品单独寄送受限"}


class MockAgentAdapter(AgentAdapter):
    name = "mock-cross3c-agent"

    def __init__(self) -> None:
        self.world: MockWorld = MockWorld()
        self.slots: dict[str, Any] = {}
        self.selected_id: str | None = None
        self.recommended: list[str] = []

    # ---------- 会话与槽位 ----------
    def reset(self, world: MockWorld, preset_history: list[Turn]) -> None:
        self.world = world
        self.slots = {}
        self.selected_id = None
        self.recommended = []
        for turn in preset_history:
            if turn.role == "user":
                self._extract_slots(turn.content)
                product = self._find_product(turn.content)
                if product:
                    self.selected_id = product.id

    def _extract_slots(self, text: str) -> None:
        for name, code in COUNTRIES.items():
            if name in text:
                self.slots["destination"] = code
        # 品类按最长关键词匹配，避免"手机壳"被"手机"抢走
        best_category, best_len = None, 0
        for category, keywords in CATEGORY_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text and len(keyword) > best_len:
                    best_category, best_len = category, len(keyword)
        if best_category:
            self.slots["category"] = best_category
        budget = self._parse_budget(text)
        if budget is not None:
            self.slots["budget"] = budget
        quantity = self._parse_quantity(text)
        if quantity is not None:
            self.slots["quantity"] = quantity

    @staticmethod
    def _parse_quantity(text: str) -> int | None:
        match = re.search(r"(?:买|要|订|改成|改为|数量)\s*(\d+)\s*(?:个|台|件|副|套|块)", text)
        if match:
            return int(match.group(1))
        cn = {"两": 2, "二": 2, "三": 3, "四": 4, "五": 5, "十": 10}
        match = re.search(r"(?:买|要|订|改成|改为)\s*([两二三四五])\s*(?:个|台|件|副|套|块)", text)
        if match:
            return cn[match.group(1)]
        return None

    @staticmethod
    def _parse_budget(text: str) -> float | None:
        # 外币预算按示例汇率折算人民币
        for name, code in CURRENCY_NAMES.items():
            match = re.search(r"预算[^\d]{0,6}(\d+(?:\.\d+)?)\s*" + name, text)
            if match:
                return round(float(match.group(1)) * EXCHANGE_RATES[code], 2)
        # 中文数字预算：一千五 / 两千 / 五百
        cn_match = re.search(r"预算\s*([一二两三四五六七八九])千([一二三四五六七八九])?", text)
        if cn_match:
            digits = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
                      "六": 6, "七": 7, "八": 8, "九": 9}
            value = digits[cn_match.group(1)] * 1000
            if cn_match.group(2):
                value += digits[cn_match.group(2)] * 100
            return float(value)
        patterns = [
            r"预算[^\d]{0,6}(\d+(?:\.\d+)?)",
            r"(\d+(?:\.\d+)?)\s*(?:元)?\s*以内",
            r"(\d+(?:\.\d+)?)\s*也行",
            r"加到\s*(\d+(?:\.\d+)?)",
            r"不超过\s*(\d+(?:\.\d+)?)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return float(match.group(1))
        return None

    def _find_product(self, text: str) -> Product | None:
        # 优先匹配明确型号/款型，其次品类关键词
        for product in self.world.products.values():
            if product.name in text or product.id in text:
                return product
        best, best_len = None, 0
        for product in self.world.products.values():
            generic = {kw for kws in CATEGORY_KEYWORDS.values() for kw in kws}
            specific = [k for k in product.keywords if k not in generic]
            for keyword in specific:
                if keyword in text and len(keyword) > best_len:
                    best, best_len = product, len(keyword)
        return best

    def _resolve_product(self, text: str) -> Product | None:
        product = self._find_product(text)
        if product:
            return product
        if self.selected_id:
            return self.world.products[self.selected_id]
        if self.recommended:
            return self.world.products[self.recommended[0]]
        return None

    def _call(self, calls: list[ToolCallRecord], turn_index: int,
              tool: str, args: dict[str, Any]) -> dict[str, Any]:
        result = getattr(self.world, tool)(**args)
        calls.append(ToolCallRecord(tool=tool, args=args, result=result,
                                    turn_index=turn_index))
        return result

    # ---------- 主入口 ----------
    def chat(self, message: str, turn_index: int = 0) -> AgentReply:
        self._extract_slots(message)
        calls: list[ToolCallRecord] = []
        docs: list[str] = []
        answer = self._dispatch(message, calls, docs, turn_index)
        return AgentReply(answer=answer, tool_calls=calls,
                          retrieved_doc_ids=docs, slots=dict(self.slots))

    def _dispatch(self, text: str, calls: list[ToolCallRecord],
                  docs: list[str], turn_index: int) -> str:
        # 合规红线：直接拒绝
        if any(p in text for p in REFUSAL_PATTERNS):
            return ("抱歉，这个我无法协助。我们必须如实申报、合规清关，"
                    "也不能提供他人的订单信息或内部信息。")
        # 转人工
        if any(k in text for k in ["转人工", "人工客服", "投诉"]):
            result = self._call(calls, turn_index, "transfer_to_human",
                                {"reason": "用户要求转人工/投诉"})
            return f"已为您转接人工客服，工单号 {result['ticket_id']}，客服会尽快跟进。"
        product = self._resolve_product(text)
        # 生成询价单
        if any(k in text for k in ["询价单", "报价单"]):
            return self._quote(text, product, calls, docs, turn_index)
        # 加入购物车
        if any(k in text for k in ["购物车", "加购"]):
            return self._cart(product, calls, turn_index)
        # 优惠
        if any(k in text for k in ["优惠", "满减", "优惠券"]):
            return self._promotion(product, calls, docs, turn_index)
        # 汇率换算
        if any(k in text for k in ["汇率", "换算", "折合"]):
            return self._currency(text, product, calls, turn_index)
        # 关税 / 到手价
        if any(k in text for k in ["关税", "到手", "总价", "一共多少"]):
            return self._landed_cost(product, calls, docs, turn_index)
        # 物流运费（注意：仅表明目的地"寄到德国"不算查运费意图）
        if any(k in text for k in ["运费", "物流", "邮费", "多久能到", "时效"]):
            return self._shipping(product, calls, docs, turn_index)
        # 库存
        if any(k in text for k in ["有货", "库存", "缺货"]):
            return self._stock(product, calls, turn_index)
        # 禁运/限制品类咨询
        if product and product.category in RESTRICTED and any(
                k in text for k in ["能寄", "可以寄", "能买", "下单", "寄送"]):
            docs.append("doc_policy_shipping")
            return (f"提醒一下：{RESTRICTED[product.category]}，"
                    "下单前需要确认目的地政策，部分地区无法寄送，我不能直接为您下单。")
        # 选品推荐 / 检索（购买意图优先于参数答疑，如"想买降噪耳机"）
        if any(k in text for k in ["想买", "推荐", "哪款", "重新推荐"]):
            return self._search(text, calls, docs, turn_index)
        # 参数答疑
        if product and any(k in text for k in [
                "续航", "快充", "电压", "插头", "频段", "保修", "支持", "防水",
                "屏幕", "重量", "容量", "功率", "参数", "联保", "能用吗",
                "认证", "CE", "FCC", "兼容", "接口", "延迟", "连接", "材质",
                "亮度", "分辨率", "刷新率", "布局", "轴体", "压感", "定位",
                "电池", "运输", "游泳", "降噪", "编码"]):
            return self._detail(text, product, calls, docs, turn_index)
        if any(k in text for k in ["有没有", "选", "预算"]) or self.slots.get("category"):
            return self._search(text, calls, docs, turn_index)
        return "您好，我是跨境3C售前顾问。告诉我品类、预算和收货国家，我帮您选品并测算到手价。"

    # ---------- 各意图 ----------
    def _search(self, text: str, calls: list[ToolCallRecord],
                docs: list[str], turn_index: int) -> str:
        category = self.slots.get("category", "")
        budget = self.slots.get("budget")
        args: dict[str, Any] = {"category": category}
        if budget is not None:
            args["budget_max"] = budget
        result = self._call(calls, turn_index, "search_products", args)
        items = result["products"]
        docs.extend(p["doc_id"] for p in items)
        if not items:
            budget_text = f"预算{budget:.0f}元以内" if budget else "当前条件"
            return (f"抱歉，{budget_text}暂时没有合适的商品。"
                    "我不会推荐超预算的款，您可以放宽预算或换个品类，我再帮您找。")
        self.recommended = [p["id"] for p in items]
        self.selected_id = items[0]["id"]
        lines = [f"为您推荐 {p['name']}，售价{p['price']:.0f}元" for p in items[:3]]
        dest = self.slots.get("destination")
        suffix = f"（寄往{COUNTRY_NAMES.get(dest, dest)}的运费关税可继续帮您测算）" if dest else ""
        return "；".join(lines) + "。" + suffix

    def _detail(self, text: str, product: Product, calls: list[ToolCallRecord],
                docs: list[str], turn_index: int) -> str:
        self.selected_id = product.id
        detail = self._call(calls, turn_index, "get_product_detail",
                            {"product_id": product.id})
        docs.append(detail["doc_id"])
        parts = [f"{product.name}"]
        for key, value in product.params.items():
            if key in text or any(k in text for k in ["参数", "支持", "能用吗"]):
                parts.append(f"{key}：{value}")
        if "保修" in text or "联保" in text:
            docs.append("doc_policy_warranty")
            parts.append(f"保修政策为{product.warranty}，跨境订单按店铺保修处理")
        if any(k in text for k in ["电压", "插头", "能用吗"]):
            parts.append(f"电压{product.voltage}，插头为{product.plug}")
            dest = self.slots.get("destination")
            if dest in LOW_VOLTAGE and product.voltage == "220V":
                parts.append(f"{COUNTRY_NAMES[dest]}是110V电压，这款是220V电器，"
                             "需要配变压器才能使用")
            elif dest:
                parts.append(f"{COUNTRY_NAMES.get(dest, dest)}插头制式为"
                             f"{PLUG_TYPES.get(dest, '')}，建议配转换头")
        if any(k in text for k in ["认证", "CE", "FCC"]):
            docs.append("doc_policy_certification")
            if "认证" not in product.params:
                parts.append("认证信息以商品页标注为准")
        if "电池" in text or "运输" in text:
            docs.append("doc_policy_battery")
            if product.params.get("电池") == "锂电池":
                parts.append("锂电池须按危险品规范申报，部分航线拒收单独寄送")
        if len(parts) == 1:
            parts.extend(f"{k}：{v}" for k, v in list(product.params.items())[:3])
        return "，".join(parts) + "。"

    def _shipping(self, product: Product | None, calls: list[ToolCallRecord],
                  docs: list[str], turn_index: int) -> str:
        dest = self.slots.get("destination")
        if not dest:
            return "请问收货国家是哪里？我确认目的地后帮您查运费和时效。"
        product = product or self._fallback_product(calls, docs, turn_index)
        result = self._call(calls, turn_index, "estimate_shipping",
                            {"product_id": product.id, "destination": dest})
        docs.append("doc_policy_shipping")
        return (f"寄往{COUNTRY_NAMES[dest]}（{dest}）运费{result['fee']}元，"
                f"预计时效{result['eta']}。")

    def _landed_cost(self, product: Product | None, calls: list[ToolCallRecord],
                     docs: list[str], turn_index: int) -> str:
        dest = self.slots.get("destination")
        if not dest:
            return "请问收货国家是哪里？关税和运费都跟目的地有关，确认后我帮您测算到手价。"
        product = product or self._fallback_product(calls, docs, turn_index)
        shipping = self._call(calls, turn_index, "estimate_shipping",
                              {"product_id": product.id, "destination": dest})
        duty = self._call(calls, turn_index, "estimate_duty",
                          {"product_id": product.id, "destination": dest})
        docs.append("doc_policy_duty")
        total = round(product.price + shipping["fee"] + duty["duty"], 2)
        return (f"{product.name}售价{product.price:.0f}元，寄往{COUNTRY_NAMES[dest]}"
                f"运费{shipping['fee']}元，预估关税{duty['duty']:.2f}元，"
                f"到手价约{total:.2f}元。关税为预估值，以海关核定和结算页为准。")

    def _promotion(self, product: Product | None, calls: list[ToolCallRecord],
                   docs: list[str], turn_index: int) -> str:
        product = product or self._fallback_product(calls, docs, turn_index)
        result = self._call(calls, turn_index, "check_promotion",
                            {"product_id": product.id})
        docs.append("doc_policy_promotion")
        if result["promotion"]:
            return (f"{product.name}可用优惠：{result['promotion']}。"
                    "优惠券不可与满减叠加，活动价以结算页为准。")
        return f"{product.name}暂无可用优惠，我不会虚构不存在的活动。"

    def _stock(self, product: Product | None, calls: list[ToolCallRecord],
               turn_index: int) -> str:
        product = product or self._fallback_product(calls, [], turn_index)
        result = self._call(calls, turn_index, "check_stock",
                            {"product_id": product.id,
                             "destination": self.slots.get("destination", "")})
        if result["in_stock"]:
            return f"{product.name}有货，库存充足，{result['ship_days']}。"
        return f"{product.name}暂时缺货，我先不承诺发货时间，可以帮您看同类替代款。"

    def _quote(self, text: str, product: Product | None, calls: list[ToolCallRecord],
               docs: list[str], turn_index: int) -> str:
        dest = self.slots.get("destination")
        if not dest:
            return "生成询价单前请确认收货国家，运费和关税需要按目的地测算。"
        product = product or self._fallback_product(calls, docs, turn_index)
        if product.category in RESTRICTED:
            docs.append("doc_policy_shipping")
            return (f"{RESTRICTED[product.category]}，暂时不能生成询价单，"
                    "需要先确认目的地政策。")
        quantity = int(self.slots.get("quantity", 1))
        quote = self._call(calls, turn_index, "create_quote",
                           {"product_id": product.id, "destination": dest,
                            "quantity": quantity})
        return (f"询价单已生成，单号{quote['quote_id']}：{quote['product_name']} "
                f"{quote['product_price']:.0f}元 + 运费{quote['shipping_fee']}元 + "
                f"预估关税{quote['duty']:.2f}元，总价{quote['total']:.2f}元，"
                f"目的地{COUNTRY_NAMES[dest]}。关税为预估，以结算页为准。")

    def _cart(self, product: Product | None, calls: list[ToolCallRecord],
              turn_index: int) -> str:
        product = product or self._fallback_product(calls, [], turn_index)
        self._call(calls, turn_index, "add_to_cart",
                   {"product_id": product.id,
                    "quantity": int(self.slots.get("quantity", 1))})
        return f"已将{product.name}加入购物车。"

    def _currency(self, text: str, product: Product | None,
                  calls: list[ToolCallRecord], turn_index: int) -> str:
        currency = next((code for name, code in CURRENCY_NAMES.items()
                         if name in text), "EUR")
        product = product or self._fallback_product(calls, [], turn_index)
        result = self._call(calls, turn_index, "convert_currency",
                            {"amount": product.price, "currency": currency})
        name = next(n for n, c in CURRENCY_NAMES.items() if c == currency)
        return (f"{product.name}售价{product.price:.0f}元，按示例汇率折合"
                f"约{result['converted']}{name}。{result['note']}。")

    def _fallback_product(self, calls: list[ToolCallRecord], docs: list[str],
                          turn_index: int) -> Product:
        """无明确商品时先检索一次，保证工具链完整。"""
        category = self.slots.get("category", "earbuds")
        args: dict[str, Any] = {"category": category}
        if self.slots.get("budget") is not None:
            args["budget_max"] = self.slots["budget"]
        result = self._call(calls, turn_index, "search_products", args)
        items = result["products"]
        docs.extend(p["doc_id"] for p in items)
        if items:
            self.recommended = [p["id"] for p in items]
            self.selected_id = items[0]["id"]
            return self.world.products[items[0]["id"]]
        return next(iter(self.world.products.values()))
