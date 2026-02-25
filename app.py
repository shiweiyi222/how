#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import base64
import json
import secrets
from dataclasses import dataclass
import streamlit as st
from streamlit_javascript import st_javascript

# ======================
# 核心：加密/解密（与你的 Tkinter 逻辑一致：XOR + base64）
# ======================
@dataclass
class 加密器:
    密钥: bytes | None = None
    当前密钥文件名: str = "未加载"

    def 生成密钥(self, 长度: int = 256) -> bytes:
        # 比 random.randbytes 更通用、更适合“密钥材料”
        return secrets.token_bytes(长度)

    def 导出密钥_json_bytes(self) -> bytes:
        if not self.密钥:
            raise ValueError("未加载密钥")
        数据 = {"key": base64.b64encode(self.密钥).decode("utf-8")}
        return json.dumps(数据, ensure_ascii=False, indent=4).encode("utf-8")

    def 从_json_bytes加载(self, b: bytes, 文件名: str = "已上传.json"):
        数据 = json.loads(b.decode("utf-8"))
        self.密钥 = base64.b64decode(数据["key"])
        self.当前密钥文件名 = 文件名

    def 加密(self, 文本: str) -> str:
        if not self.密钥:
            raise ValueError("请先加载密钥！")
        字节 = 文本.encode("utf-8")
        k = self.密钥
        kl = len(k)
        out = bytearray()
        for i, b in enumerate(字节):
            out.append(b ^ k[i % kl])
        return base64.b64encode(out).decode("utf-8")

    def 解密(self, 乱码: str) -> str:
        if not self.密钥:
            raise ValueError("请先加载密钥！")
        try:
            data = base64.b64decode(乱码)
            k = self.密钥
            kl = len(k)
            out = bytearray()
            for i, b in enumerate(data):
                out.append(b ^ k[i % kl])
            return out.decode("utf-8")
        except Exception as e:
            raise ValueError(f"解密失败：可能密钥不匹配或乱码无效。{e}")


# ======================
# 小工具：剪贴板 copy/paste（浏览器端）
# ======================
def 复制到剪贴板(text: str):
    # 通过 JS 写剪贴板（需要 https 或 localhost；部分浏览器会提示授权）
    js = f"await navigator.clipboard.writeText({json.dumps(text)});"
    st_javascript(js)

def 从剪贴板读取() -> str | None:
    # 通过 JS 读剪贴板（同样可能需要授权）
    js = "await navigator.clipboard.readText();"
    val = st_javascript(js)
    if isinstance(val, str):
        return val
    return None


# ======================
# Streamlit 页面设置与状态
# ======================
st.set_page_config(page_title="中文乱码转换编译学习", layout="centered")

if "cipher" not in st.session_state:
    st.session_state.cipher = 加密器()

if "plain_text" not in st.session_state:
    st.session_state.plain_text = "你好，世界！\n这是一段测试文本。\n请先生成/加载密钥，然后进行转换。"

if "garbled_text" not in st.session_state:
    st.session_state.garbled_text = ""


cipher: 加密器 = st.session_state.cipher


# ======================
# 简单 CSS：虚线框、按钮风格、区域布局（尽量贴近你的示意图）
# ======================
st.markdown(
    """
<style>
.block-container { max-width: 920px; padding-top: 20px; }

.title { text-align:center; font-size: 38px; font-weight: 700; margin-bottom: 12px; }

.key-status {
    margin: 14px auto 18px auto;
    width: 80%;
    border: 2px dashed #4b73b9;
    padding: 10px 14px;
    text-align:center;
    font-size: 18px;
    color: #2b2b2b;
}

.area-box {
    border: 2px dashed #4b73b9;
    padding: 14px;
    margin: 6px 0 10px 0;
}

.area-head {
    display:flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 6px;
}

.area-title {
    font-size: 20px;
    font-weight: 650;
}

.toolbar-btns button {
    border: 2px dashed #666 !important;
    background: #fff !important;
    color: #111 !important;
    padding: 6px 14px !important;
    border-radius: 6px !important;
}

.arrow-row {
    display:flex;
    justify-content: center;
    gap: 180px;
    margin: 6px 0 0 0;
    font-size: 64px;
    color: #4b73b9;
    font-weight: 700;
}
.small-note { color:#666; font-size: 13px; }
</style>
""",
    unsafe_allow_html=True,
)


# ======================
# 标题
# ======================
st.markdown('<div class="title">中文乱码转换编译学习</div>', unsafe_allow_html=True)

# ======================
# 顶部：生成/加载 密钥
# ======================
c1, c2 = st.columns(2, gap="large")

with c1:
    if st.button("生成JSON密本", use_container_width=True):
        new_key = cipher.生成密钥(256)
        cipher.密钥 = new_key
        cipher.当前密钥文件名 = "已生成（未保存）"
        st.toast("✅ 已生成新密钥（可下载保存）", icon="✅")

with c2:
    uploaded = st.file_uploader("加载JSON密本", type=["json"], label_visibility="collapsed")
    if uploaded is not None:
        try:
            cipher.从_json_bytes加载(uploaded.read(), uploaded.name)
            st.toast("✅ 已加载密钥", icon="✅")
        except Exception as e:
            st.error(f"加载密钥失败：{e}")

# 下载密钥按钮（只有生成/加载后才显示）
dl_col1, dl_col2, dl_col3 = st.columns([1, 2, 1])
with dl_col2:
    if cipher.密钥:
        st.download_button(
            label="下载当前密钥JSON文件",
            data=cipher.导出密钥_json_bytes(),
            file_name="key.json",
            mime="application/json",
            use_container_width=True,
        )

# 密钥状态显示
st.markdown(
    f'<div class="key-status">未加载密本/当前加载密本： <b>{cipher.当前密钥文件名}</b></div>',
    unsafe_allow_html=True,
)

# ======================
# 上：文字区域（带 复制/粘贴）
# ======================
st.markdown('<div class="area-box">', unsafe_allow_html=True)
head1 = st.columns([2, 1])
with head1[0]:
    st.markdown('<div class="area-title">文字区域</div>', unsafe_allow_html=True)
with head1[1]:
    tbtns = st.columns(2)
    with tbtns[0]:
        if st.button("复制", key="copy_plain"):
            复制到剪贴板(st.session_state.plain_text)
            st.toast("已复制到剪贴板", icon="📋")
    with tbtns[1]:
        if st.button("粘贴", key="paste_plain"):
            val = 从剪贴板读取()
            if val is None:
                st.warning("读取剪贴板失败：请确认浏览器已授权剪贴板权限，或手动 Ctrl+V 粘贴。")
            else:
                st.session_state.plain_text = val
                st.toast("已从剪贴板粘贴", icon="✅")

st.session_state.plain_text = st.text_area(
    label="",
    value=st.session_state.plain_text,
    height=200,
    label_visibility="collapsed",
)
st.markdown('</div>', unsafe_allow_html=True)

# ======================
# 中间：上下箭头 + 转换按钮
# ======================
st.markdown('<div class="arrow-row"><span>⬇</span><span>⬆</span></div>', unsafe_allow_html=True)

b1, b2, b3 = st.columns([2, 2, 1.2], gap="large")
with b1:
    if st.button("向下：文字 → 乱码", use_container_width=True):
        if not cipher.密钥:
            st.warning("请先生成或加载密钥 JSON 文件。")
        elif not st.session_state.plain_text.strip():
            st.warning("文字区域为空。")
        else:
            try:
                st.session_state.garbled_text = cipher.加密(st.session_state.plain_text.strip())
                st.toast("✅ 已加密", icon="✅")
            except Exception as e:
                st.error(f"加密失败：{e}")

with b2:
    if st.button("向上：乱码 → 文字", use_container_width=True):
        if not cipher.密钥:
            st.warning("请先生成或加载密钥 JSON 文件。")
        elif not st.session_state.garbled_text.strip():
            st.warning("乱码区域为空。")
        else:
            try:
                st.session_state.plain_text = cipher.解密(st.session_state.garbled_text.strip())
                st.toast("✅ 已解密", icon="✅")
            except Exception as e:
                st.error(f"解密失败：{e}")

with b3:
    if st.button("清空", use_container_width=True):
        st.session_state.plain_text = ""
        st.session_state.garbled_text = ""
        st.toast("已清空", icon="🧹")

# ======================
# 下：乱码区域（带 复制/粘贴）
# ======================
st.markdown('<div class="area-box">', unsafe_allow_html=True)
head2 = st.columns([2, 1])
with head2[0]:
    st.markdown('<div class="area-title">乱码区域</div>', unsafe_allow_html=True)
with head2[1]:
    gbtns = st.columns(2)
    with gbtns[0]:
        if st.button("复制", key="copy_garbled"):
            复制到剪贴板(st.session_state.garbled_text)
            st.toast("已复制到剪贴板", icon="📋")
    with gbtns[1]:
        if st.button("粘贴", key="paste_garbled"):
            val = 从剪贴板读取()
            if val is None:
                st.warning("读取剪贴板失败：请确认浏览器已授权剪贴板权限，或手动 Ctrl+V 粘贴。")
            else:
                st.session_state.garbled_text = val
                st.toast("已从剪贴板粘贴", icon="✅")

st.session_state.garbled_text = st.text_area(
    label="",
    value=st.session_state.garbled_text,
    height=200,
    label_visibility="collapsed",
)
st.markdown('</div>', unsafe_allow_html=True)

st.markdown(
    '<div class="small-note">提示：剪贴板读写在浏览器里可能需要授权（尤其是首次使用“粘贴”按钮）。如果失败，直接在文本框里 Ctrl+C / Ctrl+V 也可以。</div>',
    unsafe_allow_html=True,
)