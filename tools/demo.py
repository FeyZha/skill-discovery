"""Show fictional choices for one request. No discovery, file access or model calls."""
import argparse


def show_choice(person, benefit, name, lang="zh"):
    print(f"\n{person}")
    if lang == "en":
        print(f"  1. {benefit} ({name}, recommended)")
        print("  2. Continue without a skill")
        print("  3. See other options")
        return
    print(f"  1. {benefit}（{name}，推荐）")
    print("  2. 不用技能，直接回答")
    print("  3. 看看其他方案")


def show_english():
    print("Skill Discovery | Offline demo")
    print("This fixed example uses fictional people and skills.")
    print("It doesn't scan your skills, connect to the internet or call a model.")
    print("\nThree people make the same request")
    print('"Four of us are going on a picnic this Saturday. I\'ll buy everything. Help me plan and split the cost."')

    show_choice("Lin has a shopping list skill",
                "Make a picnic shopping list with quantities for four people",
                "demo-picnic-list", "en")
    show_choice("Zhou has a bill-splitting skill",
                "Total the receipts and calculate how much each friend owes you",
                "demo-split-bill", "en")
    print("\nXia has no matching skill, so the assistant answers directly")
    print("  Check everyone's dietary needs, shop for four and save the receipts.")
    print("  Divide the total by four to get each person's share.")

    print("\nIn a live chat, the assistant suggests one of your installed skills and uses it after you choose it.")
    print("The demo doesn't install any skills.")


def show_chinese():
    print("Skill Discovery | 离线合成演示")
    print("以下人物、任务和技能均为虚构。演示使用固定样例，不读取本机技能，不联网，不调用模型。")
    print("\n三个人提出了同一个请求")
    print("“周六四个人去野餐，我负责采购和垫钱。帮我安排一下，最后大家平摊。”")

    show_choice("小林装了采购清单技能", "按四人份列出野餐要买的食物、用品和数量", "demo-picnic-list")
    show_choice("小周装了分账技能", "按小票汇总野餐开销，算出另外三人各要还你多少钱", "demo-split-bill")
    print("\n小夏没有匹配的技能，助手直接回答")
    print("  先问好大家的饮食偏好，再按四人份采购。留好小票，总费用除以四就是每人应付的钱。")

    print("\n实际使用时，助手根据你自己的技能推荐。选中后才使用，演示中的技能不会被安装。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", choices=("zh", "en"), default="zh")
    if parser.parse_args().lang == "en":
        show_english()
    else:
        show_chinese()


if __name__ == "__main__":
    main()
