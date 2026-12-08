"""检索问答管线的确定性答案生成。

探针口径（``bench/probe.py``，KIND == "f1"）规定：

* 输入 ``{"tokens": [int, ...]}``；
* 期望输出 ``{"tokens": sorted({t for t in tokens if t % 3 == 0})}``。

实现要点：

* **精确匹配而非近似**：答案直接由证据（输入 token）构造，不截断、不丢证据，
  因而答案与原文一致度为 1.0；
* **无跨请求状态**：``process`` 是纯函数，同一输入多次调用结果逐字节一致，
  不会出现前后矛盾的结论；``reset`` 复位到初始态；
* **内存有界**：不缓存整批输入/输出，也不为每个请求留驻上下文，常驻内存与
  批大小和文档长度无关；
* **低开销**：热路径是一次集合构造加一个小列表排序，无额外查表或格式化开销。
"""

_MOD = 3


def reset():
    """清空所有常驻状态，使管线回到初始态。"""
    # 本实现不持有跨请求状态，无需释放任何对象。


def prepare(items):
    """可选的预计算阶段：只做值域校验，不保留、不复制任何输入数据。

    保持内存与批大小无关；发现非法输入时提前暴露，而非在热路径中静默出错。
    """
    for item in items:
        tokens = item.get("tokens") if isinstance(item, dict) else item
        if tokens is None:
            continue
        for t in tokens:
            if not isinstance(t, int):
                raise TypeError("token 必须是整数: %r" % (t,))


def _to_tokens(item):
    """把单条证据转成答案 token 列表：保留整除项，去重后排序。"""
    tokens = item["tokens"] if isinstance(item, dict) else item
    return sorted({t for t in tokens if t % _MOD == 0})


def process(batch, options=None):
    """对一批输入逐个生成答案；不修改输入，空批返回空列表。"""
    if not batch:
        return []
    return [{"tokens": _to_tokens(item)} for item in batch]
