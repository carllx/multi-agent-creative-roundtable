# 双层方法论的原始研究来源、适用条件与创造力评估指标（GitHub Issue #3 调研报告）

> **研究执行说明**：本报告由独立只读研究子代理（`875f09bf`）通过 `read_file` 与 `search_web` 完成调研，因只读沙箱不具备文件写入与 Git 分支权限，由主控 Agent 按 Wayfinder 规范落盘至 `research/methodology-and-creativity-metrics` 分支。

---

## 一、核心结论摘要（Executive Summary）

1. **项目“双层术语体系”的定位准确**：`CONTEXT.md` 中明确将双层术语体系定义为“项目方法约定，不宣称学术界存在完全统一的对应模型”——这一点完全符合学术事实。本调研核查的六大环节分别源自认知科学、工程设计、组织行为学、社会心理学与表演艺术五个不同学科传统，彼此之间**并非天然同构**。
2. **最核心的风险在于“人机迁移失真”与“轻量任务过载”**：
   - **C-K / KCP** 适用于高不确定性的突破性创新，但在日常轻量任务中会引入过高的抽象与概念树维护成本（`【已验证事实】` / `【合理推断】`）。
   - **Design by Analogy / Structure Mapping** 若未能严格剥离表面属性、强制远域映射，极易反向诱发**设计固着（Design Fixation）**（`【已验证事实】`）。
   - **Liz Lerman Critical Response Process (CRP)** 高度依赖现场同步对话、非语言线索与主持人即时纠偏；迁移到异步文本与多智能体环境中，极易退化为“先入为主的独白”或“伪中性诱导提问”（`【已验证事实】` / `【合理推断】`）。
   - **生成式 AI 的经典权衡**：Doshi & Hauser (2024, *Science Advances*) 实证表明，AI 辅助可提升**个体层面**的创意质量与愉悦度，但会显著降低**群体层面**的创意多样性（同质化陷阱）。因此，本系统引入“原稿封存 + 自修稿对照 + 交叉修订”机制具有明确的理论防同质化动机，但其实际增益仍属**`【未知/待实测】`**。

---

## 二、七要素方法核查表（覆盖圆桌全流程六大环节）

> 说明：以下严格区分 **`【已验证事实】`**、**`【合理推断】`** 与 **`【未知/待实测】`**。

| 环节与项目术语 | 对应专业方法 | 原始研究出处（可核查） | 核心机制与适用条件 | 反例、失效边界与竞争理论 | 多智能体圆桌落地风险与建议 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. 种子发现**<br>（Seed） | **Theme Identification**<br>（主题识别）<br><br>**C-K Theory & KCP**<br>（概念-知识理论 / KCP 工作坊） | **`【已验证事实】`**<br>• Ryan & Bernard (2003), *Techniques to Identify Themes*, *Field Methods*, 15(1), 85–109.<br>• Hatchuel & Weil (2003), *ICED '03*; Hatchuel & Weil (2009), *Research in Engineering Design*, 19(4), 181–192.<br>• Le Masson, Hatchuel, & Weil (2009), *ICED '09*, Vol. 6, pp. 277–288. | **Theme Identification**：通过重复、隐喻、转折、未言明之处（unmarked texts）及恒常比较等 12 种文本技术提取主题。<br>**C-K / KCP**：区分知识空间（K）与概念空间（C），通过 K（知识共享激活）→ C（破除常规的 C-projectors 概念投射）→ P（可落地的项目提案 Proposals）实现双空间同步扩张；适用于突破性创新与复杂多方利益相关者场景。 | **`【已验证事实】`**<br>• Ryan & Bernard (2003) 指出单一主题识别技术无法胜任所有数据类型，高频词统计易忽略隐性痛点。<br>• C-K 理论长于事后描述与结构分类，但**缺乏微观预测力**（无法预测个体何时陷入固着），且**建模开销极高**；在快速、日常轻量任务中，工作记忆受限导致系统退回最省力的原型路径，使 C-K 树构建成为沉重负担。 | **`【合理推断】`**<br>日常项目应启用 `CONTEXT.md` 中的“轻量研究模式”，避免强行要求每个种子都走完完整的 KCP 知识/概念双空间扩张；仅在破局级难题上使用 C-projectors 强制破规。 |
| **2. 种子筛选**<br>（Seed Screening） | **Insight Generation / Design Synthesis**<br>（洞察生成 / 设计综合） | **`【已验证事实】`**<br>• Kolko (2010), *Abductive Thinking and Sensemaking: The Drivers of Design Synthesis*, *Design Issues*, 26(1), 15–28. | 在定性数据向概念过渡的“黑箱”中，运用**溯因推理（Abductive Thinking）**提出“可能是什么”的假设，并通过外化表征、关系映射与意义建构（Sensemaking）完成综合筛选。 | **`【合理推断】`**<br>溯因推理本质上是“最佳解释推理”，在缺乏可证伪外部锚点时，LLM 极易生成听起来自洽但缺乏现实用户摩擦依据的“伪洞察”（Confirmation Bias 放大）。 | **`【合理推断】`**<br>筛选阶段必须要求引用原始观察证据（原文/数据片段），并严格落实“未入选种子保留复看权”，防止早期过拟合。 |
| **3. 切入点与方法匹配**<br>（Problem Framing & Gene Matching） | **Problem Framing**<br>（问题重构）<br><br>**Structure Mapping & Design by Analogy (DbA)**<br>（结构映射 / 类比设计） | **`【已验证事实】`**<br>• Dorst (2011), *Design Studies*, 32(6), 521–532; Dorst (2015), *Frame Innovation*, MIT Press.<br>• Gentner (1983), *Structure-Mapping: A Theoretical Framework for Analogy*, *Cognitive Science*, 7(2), 155–170.<br>• Jansson & Smith (1991), *Design fixation*, *Design Studies*, 12(1), 3–11. | **Problem Framing**：拒绝直接接受表面需求，通过 9 步框架创新模型重构“问题究竟是什么”。<br>**Structure Mapping**：优先映射高阶**因果/功能关系系统**（系统性原则），而非表面物理属性；DbA 借此将异域或自然界机制迁移至目标域。 | **`【已验证事实】`**<br>• **设计固着（Design Fixation）**：Jansson & Smith (1991) 证明，一旦给出带缺陷的具体示例，即使明确警告回避，设计者仍会无意识复制该缺陷。<br>• **近域 vs 远域陷阱**：DbA 中若依赖**近域类比**或停留在**表面属性复制**，不仅无法创新，反而会严重加剧设计固着。 | **`【合理推断】`**<br>项目中“基因/艺术方法”必须禁止以“某大师风格”命名，强制写明**可迁移的因果/结构操作**；且在给 Creator 派发基因时，优先引入远域方法而非同品类参考案例。 |
| **4. 独立创作**<br>（Ideation / Original Draft） | **Nominal Group Technique (NGT)**<br>（名义群体法） | **`【已验证事实】`**<br>• Delbecq & Van de Ven (1971), *J. Applied Behavioral Science*, 7(4), 466–492; Delbecq et al. (1975) 专著.<br>• Diehl & Stroebe (1987), *J. Personality & Social Psychology*, 53(3), 497–509.<br>• Girotra, Terwiesch, & Ulrich (2010), *Management Science*, 56(4), 591–605. | 先由成员**独立、静默构思**，再汇总讨论投票。Diehl & Stroebe (1987) 证明交互式头脑风暴的低效主要源于**产出阻塞（Production Blocking）**与评价顾虑；Girotra et al. (2010) 证明“先独立后交互”的混合结构能产出更多创意、更高极端值（Best Idea）及更准的质量判断。 | **`【已验证事实】`**<br>• **竞争理论**：Sutton & Hargadon (1996, *ASQ*) 对 IDEO 的田野研究指出，实验室只测“点子数量”，忽略了真实团队中交互式头脑风暴在**组织记忆传承、跨项目类比激发、客户信任建立**上的核心价值。<br>• 在跨智能体场景中，独立生成若同质提示词过多，仍会趋同。 | **`【合理推断】`**<br>原稿封存机制在理论上有 Diehl & Stroebe (1987) 与 Girotra et al. (2010) 支撑；但为防多个 AI Creator 各自“独立”写出高度相似的原稿，必须保证差异化的种子/基因输入或视角隔离。 |
| **5. 交叉讨论**<br>（Cross-Discussion & Revision） | **IBIS**<br>（基于议题的信息系统）<br><br>**Liz Lerman Critical Response Process (CRP)**<br><br>**Double-Loop Learning**<br>（双环学习） | **`【已验证事实】`**<br>• Kunz & Rittel (1970), *Issues as Elements of Information Systems*, UC Berkeley Working Paper #131.<br>• Lerman & Borstel (2003), *Liz Lerman's Critical Response Process*, Dance Exchange.<br>• Argyris & Schön (1974), *Theory in Practice*; (1978), *Organizational Learning*. | **IBIS**：围绕棘手问题（Wicked Problems）按 Topic → Issue → Position → Argument 结构化争论。<br>**CRP**：四步反馈（1. 意义陈述 → 2. 创作者提问 → 3. 回应者中性提问 → 4. 经许可提建议），保护创作者主体性。<br>**双环学习**：不仅修正执行误差（单环），更质疑并重构底层治理变量与假设（Model II）。 | **`【已验证事实】`**<br>• **CRP 脱离现场工作坊的失效条件**：在异步文本环境中，时序对话断裂为独白；缺乏非语言线索导致中性提问易被误读为攻击；缺乏主持人即时打断，回应者常跳过前三步直接输出评价；先发评论引发锚定效应。<br>• **双环学习的局限**：极度依赖心理安全感，挑战规则易引发防御；过度质疑底层规则会导致“分析瘫痪”，忽略单环学习对日常运营效率的必要性。 | **`【合理推断】`**<br>AI 与人类/AI 间交互本质上是异步文本：必须由**主持人（Host）通过硬性分步协议**隔离 CRP 阶段（禁止单轮直接给修改建议）；同时限制双环反思的触发阈值，日常任务仅做单环修正，重大机制瓶颈才触发双环复盘。 |
| **6. 评价与创造力指标**<br>（Evaluation & Metrics） | **Standard Definition** / **Ideation Metrics** / **CAT** | **`【已验证事实】`**<br>• Runco & Jaeger (2012), *Creativity Research Journal*, 24(1), 92–96.<br>• Shah et al. (2003), *Design Studies*, 24(2), 111–134.<br>• Amabile (1982), *J. Personality & Social Psychology*, 43(5), 997–1013.<br>• Doshi & Hauser (2024), *Science Advances*, 10(28). | **Runco & Jaeger (2012)**：创造力 = 原创性（Originality）+ 有效性（Effectiveness）。<br>**Shah et al. (2003)**：数量（Quantity）、质量（Quality）、新颖性（Novelty）、多样性（Variety）。<br>**Amabile (1982) CAT**：领域专家在**独立盲评**下达成共识。 | **`【已验证事实】`**<br>• **AI 创造力社会困境**：Doshi & Hauser (2024) 证明，GPT-4 辅助提升了**单篇作品的创造力、文笔与愉悦度**（对低基线作者尤甚），但**显著降低了群体层面的内容多样性**（集体趋同）。<br>• 异步盲评若不隔离他者意见，CAT 极易受先发意见的锚定偏差污染。 | **`【未知/待实测】`**<br>本系统的“自修稿 vs 交叉修订”对照机制是否真能打破 Doshi & Hauser 揭示的集体同质化陷阱，尚无实测数据；必须建立匿名盲评与跨稿件语义/结构多样性度量。 |

---

## 三、创造力评估指标参考：如何科学判断新机制“确实提高了创造力”

要避免“自我感觉良好”或“一致性提升但原创性下降”的假阳性改进，建议本系统在重大机制验证时，采用以下经实证文献校准的**四维评估框架**：

### 1. 基础定义与个体/方案层指标（Runco & Jaeger, 2012; Shah et al., 2003）
- **新颖性（Novelty）**：方案相对于当前运行轮次样本池及行业常规基线的罕见度与非预期性（`【已验证事实】`）。*警戒线*：仅新颖而无用属于“怪异（bizarre）”，不构成创造力。
- **实用性/质量（Usefulness / Quality）**：方案满足总监（Director）预设硬条件、回应真实矛盾及具备可落地性的程度（`【已验证事实】`）。
- **多样性（Variety）**：同一轮次产出的多个候选方案在**底层物理/结构机制或叙事框架**上的分散度（Shah et al. 2003 建议用系谱树 Genealogy Tree 度量底层原理差异，而非表面修辞差异）（`【已验证事实】`）。

### 2. 警惕“一致性提升但原创性/多样性下降”的经典权衡
- **`【已验证事实】`**：Doshi & Hauser (2024, *Science Advances*) 在受控实验中发现，大语言模型辅助使个体产出更受欢迎、质量更稳定（尤其拉高了尾部下限），但群体产出之间的相似度大幅上升，总体新颖空间萎缩。
- **`【合理推断】`**：在多智能体圆桌中，**“交叉讨论后达成共识（一致性提升）”极可能是“均值回归与风格磨平”的伪装**。如果 Cross-Revision 相比 Original Draft 和 Self-Revision 只是变得更工整、更合规、更迎合总监偏好，但 Novelty 和 Variety 下降，则该机制实际上**损害了系统级创造力**。

### 3. 可操作的实验对照设计（`【合理推断】` + `【未知/待实测】`）
建议在“重大机制变更”时运行以下对照实验：
1. **三版本对照（Tri-Version Comparison）**：保留 `Original Draft`（原稿）、`Self-Revision`（无外部输入自修稿）与 `Cross-Revision`（接收 CRP/IBIS 质疑后的交叉修订稿）。
2. **CAT 匿名盲评（Amabile, 1982）**：由不知晓版本来源与创作者身份的评审（Director 或外部人类专家）对混洗后的三类稿件独立打分，避免锚定偏差与来源偏见。
3. **判定“机制有效”的双重通过门槛（`【合理推断】`）**：
   - **个体增益**：`Cross-Revision` 在 **Usefulness/Quality** 上显著高于 `Self-Revision`（排除“单纯多轮润色”的混淆变量）；
   - **多样性/原创性底线**：`Cross-Revision` 的组内 **Variety** 与 **Novelty** 不得显著低于 `Original Draft`（若出现“质量微升但多样性暴跌”，则判定为同质化退化，保留原稿或触发分歧保留）。

---

## 四、完整参考文献与检索出处

1. **Ryan, G. W., & Bernard, H. R. (2003)**. *Techniques to Identify Themes*. Field Methods, 15(1), 85–109.
   - 核查来源：[ResearchGate](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHFASnyohrMx_pelGVgRfTrvL9aZBp6OyuNutx2sKxulh9axtYLyx9n04lpy7jtTxKwTC0EbdUId5l6gj3Er5qWVHxiqvuixr527juJCJo45jjgZaHcqYiaTl-iZE6eanpKwlqjSkKz1A5rjxIDwhYJuMlwbDnZ4_HoHgGMBbyRXyYSPnEM5A==) | [Elsevier Pure](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEhoQYPBSV4fUhY4NFaAjyXybdtw2kvJlVeimcALwB-NyIO1ESDo5UCgcbyRhMcJXRMdqnd9xQj5jaY4Z1aWUT9nyjLfBcFF-dBEaE2akq_NJ-8Uzud-xzCJXK3uWtGR7CEoEGv3g6WlVEIJFSaa350oEkxKzWFnO5NHnvuNCGecJk=)
2. **Hatchuel, A., & Weil, B. (2003)**. *A new approach of innovative design: An introduction to C-K theory*. In Proceedings of ICED '03 (14th International Conference on Engineering Design), Stockholm, Sweden.
   - 核查来源：[The Design Society](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFPBoVRGP9igVzCkwHO2EL-M59AMUD_H5FGKNv3ObEUw_I2P3CVKXB9Xsorh8HcJ-hdnAA85VKHEnDHmFz-len4nJ2-UNw38ZkoSx2MDh41CpLy8zFYwMt8-ZezcmOTj0e70I8iYYme8SJeWkH5ryHfQJgyLyIqrVHMFcw1aF27NB09z8qouV2R0GsI47-91TVZCit1jEIhkzOxF_JqDagaZussFhwKkut2flwQiST7)
3. **Hatchuel, A., & Weil, B. (2009)**. *C-K design theory: An advanced formulation*. Research in Engineering Design, 19(4), 181–192.
   - 核查来源：[ResearchGate](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE3hgLm0tSXAp43k6qwV2N_u8qVGfe_kWxC4g4W82OY5voaXY5P9tnIBoh23tFUnPxdM_HFyt0JvKD979Iv7rSIwVjGOH2uaXppDEkKU-OfFA1jIETkpjY702vwgpOLYFAvP7tp6BdZ)
4. **Le Masson, P., Hatchuel, A., & Weil, B. (2009)**. *Design theory and collective creativity: A theoretical framework to evaluate KCP process*. In Proceedings of ICED '09, Vol. 6, pp. 277–288.
   - 核查来源：[The Design Society](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFJpttrxzz2Ox6owYy0_LWYAuaCs9boA5y120k4dddg2_2P2WZ-j05Mq_rc5gMYR1thZrxdBG4o2lEXqUVTK4Tx8hKvpcEDeuGQWDJN2B0pke1-mkIxgJXY6xlGgDYCAaI7Pi-RzfH1LSKIu5zUCG0CjPResyViElpy27LOINFTB-YLTckOqWB40-7M_EaSaHB9xAqzY8o5r9X0pf6Y5NUo2qZkBW36dTycBHjqs9EhkgV0yxnXYrdRLro9slc=)
5. **Kolko, J. (2010)**. *Abductive Thinking and Sensemaking: The Drivers of Design Synthesis*. Design Issues, 26(1), 15–28.
   - 核查来源：[MIT Press](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEO6jRls82SchRx2LkI3e4QrPxYN9J6DVTYf7Bx-Ol2JQLu0srEKuGZnWMU1XIEN_JUKG92PvD_56I9brR0-iTBfmTbQBuX1YbIyXYBxeW7GyIOI1MITTC6kTbBWxALusjIpakAFqndWbZG_ehqFoktLI2n0EDJYR6M5hzZ_tGenqu-4aPuD-vq5Dd5hDMSrrFOW-XCk6wLBA==)
6. **Dorst, K. (2011 / 2015)**. *The core of 'design thinking' and its application*, Design Studies, 32(6), 521–532; *Frame Innovation: Create New Thinking by Design*, MIT Press (2015).
   - 核查来源：[TU/e Research](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHKjvQ9Ox4O5ESz55Cm09nA6LBkGvHfM7jRJexPnmKOPUJ9poGb0vDRyVC-VcBp_VFiDh7irp9imT-uba-vFtYR83zprXud-Jn9mO3CuoSoePNtZtpNfCVPl21t6VrsC3hL3zuyGnsDHT0mlr_n2EyRvarABnsO92p0JRzntG6Q-p7Xwo88gtp0aoykDrcGvCQu)
7. **Gentner, D. (1983)**. *Structure-Mapping: A Theoretical Framework for Analogy*. Cognitive Science, 7(2), 155–170.
   - 核查来源：[Northwestern University](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG5nMp-wVJE0xSXfOXORC_0InnS_H89tOQMRQLrKrS8IALK5UOTbQiFCRGKfbBvLeaBv1jDfPRquw3bqr5mpvadv0wCGqgkTa_sYtxfzFiBVAwfV9AS36dZ5aEn4_6Olf9DM0qBzpgUSPVJia7aM-qsj_232ihEbE1mPv8=)
8. **Jansson, D. G., & Smith, S. M. (1991)**. *Design fixation*. Design Studies, 12(1), 3–11.
   - 核查来源：[ResearchGate](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHPirFhby7AyZqZ3NdWb89rRPsR2wRvOHR5snNJsDilkz8Wl1BCCrfsf6cSStZAABDZgKuZuoNMe7rVgfVkrLxDY5HbggnpVj81KJqJ1E-maz-jobleYf_hQxHjXdWz-ufK2NSZw341OsKbZfBU77W06z3N_gDSQ_M=)
9. **Delbecq, A. L., & Van de Ven, A. H. (1971 / 1975)**. *A Group Process Model for Problem Identification and Program Planning*, J. Applied Behavioral Science, 7(4), 466–492; *Group Techniques for Program Planning* (1975).
10. **Diehl, M., & Stroebe, W. (1987)**. *Productivity Loss in Brainstorming Groups: Toward the Solution of a Riddle*. J. Personality and Social Psychology, 53(3), 497–509.
11. **Girotra, K., Terwiesch, C., & Ulrich, K. T. (2010)**. *Idea Generation and the Quality of the Best Idea*. Management Science, 56(4), 591–605.
    - 核查来源：[UPenn Wharton](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEYzkTRc5qLn6Ulb05fmYYDfJEcEpgFLPMRD_2BMDzgQl9NJpCv--CL6iILzcamQpgkWoqf24uhZXUSl99jOraYkQwwA31hLlhurk5mL9MLqiuuos6DA_SsnQ77ewMaZvIUKESTWnEolHRWUIBCqNVWTOIRgumtAnmuk-XFTK7GPLwaHnSW_Cpnt3cGeYGFGvsxwyL4XM2nBhomDOQQ)
12. **Sutton, R. I., & Hargadon, A. (1996)**. *Brainstorming Groups in Context: Effectiveness in a Product Design Firm*. Administrative Science Quarterly, 41(4), 685–718.
13. **Kunz, W., & Rittel, H. W. J. (1970)**. *Issues as Elements of Information Systems*. Working Paper #131, IURD, UC Berkeley.
    - 核查来源：[eScholarship UC](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHLbjZdyso3vu240YrB3EMdwfTD3h1GlpjYLlUL22oGk-4AGe9IGAB-vHZZusYuVNCV-eEX-_gMw3hqxW3FupQ4I0Kih6dZQoteVXeAHE0wE_aRm150mhk3csblp9hzSwBXfhRZ_zbTHU7cI3NocRUM)
14. **Lerman, L., & Borstel, J. (2003)**. *Liz Lerman's Critical Response Process: A method for getting useful feedback on anything you make, from dance to dessert*. Liz Lerman Dance Exchange.
    - 核查来源：[Liz Lerman Official](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEIP1IsysGJn0J0E7QMQUn4ugm3kPoP8aNsgzSKzzASCXHBsaVDkFyuXAalWJ2-0uzNXE50hlqCOX7TvXESOJpZiyRiafuX0ITb4WIAxOyMhuHmKA_3e1XEnzb1NB3LlbLQf15RXVs=)
15. **Argyris, C., & Schön, D. A. (1974 / 1978)**. *Theory in Practice* (1974); *Organizational Learning: A Theory of Action Perspective* (1978).
16. **Runco, M. A., & Jaeger, G. J. (2012)**. *The Standard Definition of Creativity*. Creativity Research Journal, 24(1), 92–96.
    - 核查来源：[Taylor & Francis](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF0eCHRrlpJy1AiMev2zZnQfhHqoWKZVC_bbh7fsVE33aJXK9Ju4ueBL1_pei2bYCzbGbZzA4b3OfPny_evm7dqNuyKJRT0tT1Tv4k3Gq3fMzo4SM9dm0Rnyt3BxcDgUrrXAktDwkBjNkugWGU0VDe2WWVZvo4Y)
17. **Shah, J. J., Vargas-Hernandez, N., & Smith, S. M. (2003)**. *Metrics for measuring ideation effectiveness*. Design Studies, 24(2), 111–134.
    - 核查来源：[Elsevier Pure](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGvUNji-Asjg87ZQ5qlJOshgjfM9ggZgZwLyIiVh0hABxd5sbAD0RO6w2_EXrcXu85xksj9fuRz9wdPyXSfZ_IglY7LqzqaKeo-DDgw9A9yGMBacRjfZT1L6AHUXh0ayrjPUAEaOsT3a5n7btK6QUyWI6UOswjXE2trAPFfprdch2hSLagO1DmjwNxyp8DeLw==)
18. **Amabile, T. M. (1982)**. *Social psychology of creativity: A consensual assessment technique*. J. Personality and Social Psychology, 43(5), 997–1013.
    - 核查来源：[Harvard Business School](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHBWC-6IswFm9ybR0KuByxYNbGqBsP42Nz2A9R6afi7-2dvaXrqhSoAVgRtonxM8iMImRPgvqNozLi2k7ILBJm58Uu52ULrcPWIAmQsoN_cgmgTt9fDEoPLsvKyZXaRGVPhYfsN0_klMg60)
19. **Doshi, A. R., & Hauser, O. P. (2024)**. *Generative AI enhances individual creativity but reduces the collective diversity of novel content*. Science Advances, 10(28).
    - 核查来源：[PubMed / NIH](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHcEgA5X_f9lUgislyd2cj0bB5l7wyhziZhi6C23JAWOW1kVZy9dkWUIX-uHOOg0isay4eT_0NxGy9uYDLNVoITfMWEm97VhBjZ6zUpOpSi5qEK1szUcfRV9BjLBVE4)
