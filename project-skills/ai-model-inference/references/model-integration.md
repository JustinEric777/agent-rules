# 可复用模型推理模块规范

> **按需查阅**：边界与目录（§1–2）· 基类与推理骨架（§3–4）· 注册/工厂/缓存契约（§5–7）· 输入输出/离线权重/资源释放（§8–10）· 审查清单与验证脚本（§11–12）。

以下以图像推理和完整注册体系为例。构造参数、基类、输入类型和缓存策略以目标项目为准。示例中的占位实现仅说明阶段职责。

## 1. 模块边界

`ai/model` 只负责模型推理层。它回答五个问题：

- 如何描述一个模型注册记录。
- 如何按注册记录创建推理类实例。
- 如何加载、缓存、卸载模型资源。
- 如何把输入转换成模型可接受的格式。
- 如何把模型输出转换成稳定结果。

不要把调用编排、展示、请求处理、任务排期或业务决策写入 `ai/model`。这些能力可以调用模型推理层，但不属于本 skill 的规则范围。

## 2. 推荐结构

```text
ai/model/
├── __init__.py
├── base_inference.py
├── registry.py
├── factory.py
├── loader.py
├── <task>/
│   ├── __init__.py
│   └── <model>.py
└── <other_task>/
    ├── __init__.py
    └── <model>.py
```

职责划分：

| 文件 | 职责 |
|---|---|
| `base_inference.py` | 定义 `BaseInference`、`InferenceResult` 和统一 `run()` 流程。 |
| `registry.py` | 解析模型注册记录，提供按 task/name 查询的只读接口。 |
| `factory.py` | 动态导入 `inference_class`，校验子类关系，实例化推理类。 |
| `loader.py` | 提供懒加载、缓存、内存估计、淘汰和统一卸载。 |
| `ai/model/<task>/<model>.py` | 单个模型或一组兼容权重的 wrapper。 |

## 3. 基类契约

`BaseInference` 推荐包含：

- `model_name: str`：结果标记和日志定位使用的模型名。
- `model_path: Path`：本地权重目录或文件。
- `device: str`：推理设备，例如 `cpu`、`cuda`、`cuda:0`。
- `_model: Any`：底层模型对象。
- `_loaded: bool`：模型资源是否可用。
- `is_loaded`：只读加载状态。
- `load_model()`：加载权重和必要资源。
- `unload_model()`：释放权重和必要资源。
- `preprocess(image, **kwargs)`：输入预处理。
- `predict(inputs)`：模型前向。
- `postprocess(outputs, **kwargs)`：输出后处理。
- `run(image, **kwargs)`：统一串联 `load_model`、`preprocess`、`predict`、`postprocess`，并返回 `InferenceResult`。

`InferenceResult` 推荐包含：

- `data`：模型输出数据。
- `model_name`：使用的模型名。
- `duration_ms`：推理耗时。
- `metadata`：额外元数据。

## 4. 推理类骨架

```python
from typing import Any

import numpy as np

from ai.model.base_inference import BaseInference


class ExampleInference(BaseInference):
    def __init__(
        self,
        model_name: str = "example",
        model_path: str = "",
        device: str = "cpu",
        confidence_threshold: float = 0.5,
        **kwargs: Any,
    ):
        super().__init__(model_name, model_path, device, **kwargs)
        self._processor: Any | None = None
        self._confidence_threshold = confidence_threshold

    def load_model(self) -> None:
        # 只从 self.model_path 加载本地权重。
        self._model = ...
        self._processor = ...
        self._model = self._model.to(self.device).eval()
        self._loaded = True

    def unload_model(self) -> None:
        self._model = None
        self._processor = None
        self._loaded = False

    def preprocess(self, image: np.ndarray, **kwargs: Any) -> dict[str, Any]:
        return {"image": image}

    def predict(self, inputs: dict[str, Any]) -> dict[str, Any]:
        return {"outputs": self._model(inputs["image"])}

    def postprocess(self, outputs: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        return {"result": outputs["outputs"]}
```

骨架规则：

- 构造参数保持可由工厂统一传入。
- 私有资源使用 `_model`、`_processor`、`_tokenizer`、`_session` 等字段集中保存。
- 成功路径最后设置 `_loaded = True`。
- 卸载路径必须把大对象置空，并设置 `_loaded = False`。
- 不在构造函数里加载重权重；构造只保存参数。

## 5. 注册记录契约

模型注册记录至少应能表达：

| 字段 | 作用 |
|---|---|
| `task_type` | 任务类型，例如分类、检测、分割、深度估计。 |
| `name` | 注册名，用于缓存键和查找。 |
| `path` | 本地权重目录或文件。 |
| `inference_class` | 推理类全限定导入路径。 |
| `device` | 默认推理设备。 |
| `max_memory_mb` | 估算缓存占用。 |
| `model_name` | 底层库需要的模型名，可选。 |
| `confidence_threshold` | 置信度阈值，可选。 |

注册规则：

- `inference_class` 必须能动态导入。
- 导入结果必须是 `BaseInference` 子类。
- `path` 不应是环境专属硬编码路径。
- `device` 默认保守使用 `cpu`，只有明确需要时才改用加速设备。
- `max_memory_mb` 用于缓存容量估计，不能随意省略。

## 6. 工厂实例化契约

工厂层只负责三件事：

- 从注册记录取出模型参数。
- 动态导入推理类并校验继承关系。
- 使用统一构造参数创建实例。

工厂采用独立参数时可参考下方映射。采用配置对象时应保持原签名。

```python
{
    "model_path": record.path,
    "model_name": record.model_name or record.name,
    "device": requested_device or record.device,
    "confidence_threshold": record.confidence_threshold,
}
```

工厂层不要：

- 加载模型权重。
- 处理输入图片。
- 执行推理。
- 缓存模型对象。
- 吞掉导入错误或实例化错误。

## 7. 加载缓存契约

加载层负责模型对象生命周期：

- 以任务和模型身份为基础，按需加入权重版本、设备及影响实例复用的配置。
- 缓存命中时更新 `last_used_at` 和 `use_count`。
- 缓存未命中时通过工厂创建实例，再调用 `load_model()`。
- 写入缓存前检查容量；容量不足时按 LRU 淘汰。
- 淘汰、手动清理或全量清理时必须调用 `unload_model()`。
- 加载失败必须抛出可诊断错误，不应写入缓存。
- 多线程环境下使用锁保护缓存结构。

缓存条目推荐包含：

- `model`
- `loaded_at`
- `last_used_at`
- `memory_mb`
- `use_count`

## 8. 输入输出契约

输入规则：

- `run()` 的输入通常是 `np.ndarray`。
- 基类可以统一处理颜色通道和尺寸，也可以由子类明确处理；同一项目内必须保持一致。
- 如果子类需要原始尺寸，使用 `image_shape`、`original_size` 或等价字段显式传递。
- 文本提示、检测框、阈值、类别集合等额外输入通过 `**kwargs` 传递。

输出规则：

- `postprocess()` 返回结构化对象，通常是 `dict[str, Any]`。
- 同一 task 下不同模型的字段语义应兼容。
- 大型数组、mask、热力图和向量必须有清晰归属：要么作为明确字段返回，要么转换成摘要。
- 输出中的数值类型应尽量可序列化；必要时将 numpy 标量转换成 Python 标量。

常见 task 输出建议：

| task | 推荐字段 |
|---|---|
| 分类 | `classifications`、`label`、`score`、`category` |
| 检测 | `detections`、`bbox`、`label`、`score`、`count` |
| 分割 | `masks`、`mask_type`、`labels`、`scores`、`image_shape` |
| 深度估计 | `depth_values`、`image_shape`、`value_range` |
| 抠图 | `alpha`、`mask`、`image_shape` |
| OCR | `texts`、`bbox`、`score`、`language` |

## 9. 本地权重与离线加载

必须遵守：

- 优先从 `self.model_path` 加载。
- 外部模型库如果支持离线参数，应显式启用，例如 `local_files_only=True`。
- 缺少权重、缺少配置、缺少 tokenizer 或处理器时，错误应包含模型名和路径。
- 不在推理路径里临时下载权重。
- 不把临时文件写入权重目录，除非该目录明确允许作为运行时工作目录。

## 10. 资源释放

`unload_model()` 至少处理：

- 将 `_model` 置为 `None`。
- 将处理器、tokenizer、session、编译图、缓存句柄等置为 `None`。
- 设置 `_loaded = False`。
- 如果使用 GPU，可在项目允许时清理对应设备缓存。
- 如果打开文件句柄、会话或进程，应显式关闭。

## 11. 审查清单

- 推理类是否继承 `BaseInference`。
- 构造参数是否兼容统一工厂实例化。
- `load_model()` 是否只从本地权重加载。
- `load_model()` 是否只在成功后设置 `_loaded = True`。
- `unload_model()` 是否释放所有大资源并重置 `_loaded`。
- `preprocess()` 是否明确颜色、尺寸和额外参数约定。
- `predict()` 是否只做前向推理，并使用无梯度上下文。
- `postprocess()` 是否返回稳定结构。
- 同一 task 下输出字段是否兼容。
- 动态导入路径是否指向真实类。
- 缓存淘汰是否调用卸载逻辑。
- 错误是否可诊断，而不是静默返回伪成功。

## 12. 通用验证脚本

使用本 skill 自带脚本做静态检查：

```bash
python .agents/skills/ai-model-inference/scripts/validate_model_module.py --project-root .
```

脚本检查：

- 必需核心文件是否存在。
- `BaseInference` 是否存在关键方法。
- 推理类是否实现关键阶段方法。
- 推理类是否继承统一基类。
- `load_model()` 是否设置加载状态。
- `unload_model()` 是否重置加载状态。
- 外部模型库加载是否可见离线参数。
- 动态导入校验、缓存淘汰和卸载语义是否可见。
