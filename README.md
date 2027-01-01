# Computational Chemistry Notes

**Mathematics and Algorithms** · 计算化学笔记：数学与算法

Ethanol and dimethyl ether are built from exactly the same atoms, so why is one more stable than the other? A computer can answer that without anyone lighting a burner, and these notes show how. The story starts with one equation, the Schrödinger equation. It describes the electrons in every molecule, yet for almost all of them it is far too hard to solve exactly. So chemists learned to bargain with it: simplify here, approximate there, and pay a little accuracy for a lot of speed. Each method in these notes is one of those bargains, from treating bonds as tiny springs to Hartree-Fock, density functional theory, excited states, and chemical reactions. We look at what each one changes, why it works, and what it costs, with small examples and exercises along the way. New chapters arrive one at a time.

乙醇和甲醚由完全相同的原子组成，为什么一个比另一个更稳定？不用点燃酒精灯，计算机就能回答，这份笔记讲的就是它怎样做到。故事从一个方程开始：薛定谔方程。它描述了每个分子里的电子，可是对几乎所有分子来说，它都难到无法精确求解。于是化学家学会了和它“讨价还价”：这里简化一点，那里近似一点，用少许精度换来快得多的速度。笔记里的每种方法都是这样一笔交易，从把化学键看成小弹簧，到 Hartree-Fock、密度泛函理论、激发态和化学反应。我们会看清每种方法改动了什么、为什么行得通、代价是什么，一路配有小例子和习题。笔记一章一章地更新。

**Read online:** [English](https://guoqing-chem.github.io/computational-chemistry-notes/en/index.html) · [中文](https://guoqing-chem.github.io/computational-chemistry-notes/zh/index.html)

## Chapters

<!-- chapters:start (written by build.py) -->

### Part I. Getting to know computational chemistry<br>第一篇 认识计算化学

1. [What computational chemistry is good for](https://guoqing-chem.github.io/computational-chemistry-notes/en/ch01.html)<br>
    [计算化学有什么用](https://guoqing-chem.github.io/computational-chemistry-notes/zh/ch01.html)（中文版）
2. Overview: putting every term on one map (coming soon)<br>
    分类总览：把所有名词放进一张地图（中文版，待更新）
3. Common software: same equation, different approaches (coming soon)<br>
    常用软件：同一个方程，不同的做法（中文版，待更新）

### Part II. Without electrons: force fields and motion<br>第二篇 不算电子：力场与运动

4. Molecular mechanics: treating chemical bonds as springs (coming soon)<br>
    分子力学：把化学键看成弹簧（中文版，待更新）
5. Geometry optimization: finding the lowest-energy structure (coming soon)<br>
    几何优化：怎样找到能量最低的结构（中文版，待更新）
6. Molecular dynamics: how atoms move over time (coming soon)<br>
    分子动力学：原子怎样随时间运动（中文版，待更新）

### Part III. From the Schrödinger equation to a matrix equation<br>第三篇 从薛定谔方程到矩阵方程

7. The Schrödinger equation: where every method starts (coming soon)<br>
    薛定谔方程：一切方法的起点（中文版，待更新）
8. The variational principle: turning an equation into a minimization (coming soon)<br>
    变分原理：把解方程变成求最小值（中文版，待更新）
9. Basis sets and overlap: building orbitals from known functions (coming soon)<br>
    基组与重叠：用已知函数拼出轨道（中文版，待更新）
10. Hartree-Fock: each electron feels an average of the others (coming soon)<br>
    Hartree-Fock：每个电子感受平均作用（中文版，待更新）
11. The self-consistent field cycle: correcting until nothing changes (coming soon)<br>
    自洽场循环：反复修正直到前后一致（中文版，待更新）

### Part IV. More accurate methods<br>第四篇 算得更准

12. Electron correlation: recovering what the mean field misses (coming soon)<br>
    电子相关：补上平均场漏掉的部分（中文版，待更新）
13. Density functional theory: energy from the electron density (coming soon)<br>
    密度泛函理论：用电子密度算能量（中文版，待更新）
14. Open shells and multireference methods: when one determinant is not enough (coming soon)<br>
    开壳层与多参考：一个行列式不够用时（中文版，待更新）
15. Excited states: after a molecule absorbs light (coming soon)<br>
    激发态：分子吸收光以后（中文版，待更新）

### Part V. From formulas to reactions<br>第五篇 从公式到反应

16. How integrals are computed: turning formulas into numbers (coming soon)<br>
    积分怎样算：把公式变成数字（中文版，待更新）
17. Gradients, frequencies, and transition states: from energy to reaction (coming soon)<br>
    梯度、频率与过渡态：从能量到反应（中文版，待更新）

<!-- chapters:end -->
