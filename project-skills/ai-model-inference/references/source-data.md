# 模型推理模块源数据说明

## 1. 规则边界

本 skill 的源数据只来自 `ai/model` 模块形态，目标是抽象出跨项目可复用的模型推理层规则。下面路径只表示可复用边界和抽象来源，不绑定任何具体项目。

## 2. 源数据清单

| 源数据 | 路径 | 提炼内容 |
|---|---|---|
| 推理基类 | `ai/model/base_inference.py` | `BaseInference`、`InferenceResult`、`run()`、`load_model`、`unload_model`、`preprocess`、`predict`、`postprocess`。 |
| 模型注册 | `ai/model/registry.py` | 模型记录字段、按 task/name 查询、注册数据解析、缺失模型错误。 |
| 动态实例化 | `ai/model/factory.py` | `inference_class` 动态导入、子类校验、统一构造参数、实例化错误。 |
| 加载缓存 | `ai/model/loader.py` | 懒加载、LRU 缓存、内存估计、缓存命中、淘汰、清理和预热。 |
| 任务子目录 | `ai/model/<task>/<model>.py` | 单模型 wrapper 的加载、预处理、推理、后处理和卸载。 |

## 3. 抽象规则

- `ai/model` 只负责模型推理层，不负责调用编排、展示或业务决策。
- `BaseInference` 是推理类统一入口，`run()` 串联完整推理生命周期。
- 注册记录描述模型身份、权重位置、类路径、设备和内存估计。
- 工厂只做动态导入和实例化，不加载权重。
- 加载器只管理生命周期和缓存，不改变模型输出语义。
- 单模型 wrapper 只封装模型库差异，不改变 task 的稳定输出契约。
- 本地权重加载、离线优先和明确资源释放是跨项目复用的底线规则。
