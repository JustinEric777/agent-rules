---
name: ai-model-inference
description: "新增、替换或审查模型推理适配器、注册工厂、多后端隔离、缓存与资源释放时使用。仅改上层流程、页面或打包不触发。"
license: MIT
---

# 模型推理接入

> **适用范围**：本规范中的模型契约、多后端物理隔离、零训练依赖、资源租约与真实硬件设备核验原则**跨语言通用**（Python、Go、Rust、C++ 推理服务均适用）；文末附带的静态脚本 `validate_model_module.py` 仅适用于匹配的 Python 工程布局。

先读目标项目的协作规则，沿一条实际调用路径确认构造参数、权重来源、输入输出、错误传播和资源所有者。把权重加载、输入转换、推理、输出转换和释放放在模型适配层。业务判断、任务编排和展示留在调用层。

1. 复用现有接口和目录。项目可能使用 `ai/model`、`src/<包>/inference` 或独立适配器。已有基类时遵守基类契约。单模型项目按需增加抽象、注册或缓存。
2. 沿用工厂签名，核对传入配置对象还是独立参数。动态加载只允许受信任的登记项，检查类路径和接口匹配。启动时不隐式联网拉取权重，设备、路径和阈值来源可追溯。优先在适配层处理第三方差异。
3. 明确输入的类型、形状、单位和有效范围。图像额外检查色彩通道、缩放和归一化。框架支持时使用推理模式。保持同任务结果字段、坐标、错因和失败语义稳定。多后端项目保持物理隔离：`shared/` 仅放纯数值前后处理、严禁导入推理运行时（`onnxruntime`/`rknn`/`rknnlite`/`openvino`/`tensorrt`）；不同硬件后端子目录（如 `onnx/` 与 `rk3588/`）禁止互导；运行推理路径禁止引入训练或离线转换依赖（如 `torch`/`torchvision`/`open_clip`），转换脚本归入独立依赖组。
4. 加载成功后才标为可用，失败释放部分资源并允许重试。共享缓存按权重版本、设备及影响实例的配置区分，检查并发装载、在用保护、容量与淘汰。释放模型、处理器、会话等资源，重复卸载应安全。
5. 用小型替身或本地夹具验证成功、无效输入、加载失败、重复调用和释放。明确区分结构检查、替身验证和真实后端结果。真实硬件（iGPU/NPU）验收须核实实际编译执行设备（如 `EXECUTION_DEVICES`），不能仅凭设备字符串或加载成功推定执行；排查同输入重复推理数值漂移时固定权重、预处理与缓存变量逐级定位；替代设备证据单列，不得覆盖原目标板端缺口。真实权重、下载及性能验收按目标项目授权和实际范围执行。

需要参考模块职责时查[来源与边界](references/source-data.md)。已有注册、工厂和加载器时查[完整适配示例](references/model-integration.md)，按目标项目裁剪。

## 可选静态检查

仅适用于使用 BaseInference、base.py 或 base_inference.py、registry.py、factory.py、loader.py 的布局。项目根执行以下命令，其他同构目录通过 --model-dir 指定相对路径。

```bash
python3 -I -B .agents/skills/ai-model-inference/scripts/validate_model_module.py --project-root . --model-dir ai/model
# 需要同时拦截训练/转换依赖时追加：
python3 -I -B .agents/skills/ai-model-inference/scripts/validate_model_module.py --project-root . --model-dir ai/model --forbid-imports torch,torchvision,open_clip
```

检查器通过 AST 和文本信号判断部分约定，包括 `shared/` 零推理运行时、多后端子目录互不交叉及可选禁用导入，不导入应用或加载模型。其他布局使用项目现有测试和调用契约，避免为适配检查器更改产品结构。

核对实际后端、设备标识、模型摘要、预处理版本和精度。缓存按兼容键隔离。初始化失败释放已取得资源，取消后等在途任务退出再归还租约。替代设备单列证据，不能覆盖原目标缺口。真实推理须有明确专项范围。
