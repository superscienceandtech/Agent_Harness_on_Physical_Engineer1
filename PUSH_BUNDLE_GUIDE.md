# Git bundle দিয়ে branch push করার নির্দেশনা

এই ধাপগুলো কেবল team admin বা Git ব্যবহার করতে জানে এমন team member-এর জন্য।
`rini_planner_git_bundle.bundle` file-টি একটি folder-এ রাখুন, তারপর সেই folder-এ
PowerShell খুলে চালান:

```powershell
git clone --branch codex/rini-planner .\rini_planner_git_bundle.bundle rini-planner
Set-Location .\rini-planner
git remote set-url origin https://github.com/superscienceandtech/Agent_Harness_on_Physical_Engineer1.git
git push --set-upstream origin codex/rini-planner
```

Push করার GitHub account-এর target repository-তে Write access থাকতে হবে। এরপর
GitHub-এ `codex/rini-planner` থেকে `feature/planner`-এ একটি pull request খোলা যাবে।
