"""Show fictional choices for one request. No discovery, file access or model calls."""


def show_choice(person, benefit, name):
    print(f"\n{person}")
    print(f"  1. {benefit}（{name}，推荐）")
    print("  2. 不用技能，直接回答")
    print("  3. 看看其他方案")


def main():
    print("Skill Discovery | 离线合成演示")
    print("以下人物、任务和技能均为虚构。演示使用固定样例，不读取本机技能，不联网，不调用模型。")
    print("\n三个人提出了同一个请求")
    print("“周六四个人去野餐，我负责采购和垫钱。帮我安排一下，最后大家平摊。”")

    show_choice("小林装了采购清单技能", "按四人份列出野餐要买的食物、用品和数量", "demo-picnic-list")
    show_choice("小周装了分账技能", "按小票汇总野餐开销，算出另外三人各要还你多少钱", "demo-split-bill")
    print("\n小夏没有匹配的技能，助手直接回答")
    print("  先问好大家的饮食偏好，再按四人份采购。留好小票，总费用除以四就是每人应付的钱。")

    print("\n实际使用时，助手根据你自己的技能推荐。选中后才使用，演示中的技能不会被安装。")


if __name__ == "__main__":
    main()
