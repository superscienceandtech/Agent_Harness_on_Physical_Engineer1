# tayef-work: Tayef-এর PLE experiment workspace

২৩ Dec 2026-এ তৈরি। এখানে বাকি কাজগুলোর জন্য যা কিছু run ছাড়াই করা সম্ভব, সব তৈরি করে রাখা আছে।
কাজের মোট progress এখন প্রায় **~৫০%** (আগে ছিল ২৩%)। বাকি অংশের প্রায় সবটাই নির্ভর করে real run-এর উপর।

```
tayef-work/
  harness/                 নিজস্ব git repo: kit validate pass করে, local commit হয়ে আছে (এখনো push করা হয়নি)
    harness.py serve.py    minimal loop + ৫টা ablation switch (INVENTORY, ENG_PROMPT, MCP, VERIFY, MAX_STEPS)
  experiments/
    experiments.yaml       E0–E5 আর budget sweep-এর matrix, model-এর নাম, task set (smoke/quick/checks/full)
    run_experiment.py      এক command-এ variant তৈরি → eval/run.py → ledger-এ যোগ
    PLAN.md                কোন দিন কোন run, compute-এর বাস্তব অবস্থা
  writeup/
    writeup_draft.md       আপনার Writeup section-গুলো (criteria 1, 3, 4, setup, limitations)। কোনো সংখ্যা হাতে লেখা নেই
    render_writeup.py      ledger থেকে সব সংখ্যা ও table বসায়, word count করে, --strict দিলে missing সংখ্যা ধরে
  tests/test_harness.py    fake model দিয়ে ৭টা offline test (সব pass করছে)
  preflight.sh             run শুরুর আগে সব কিছু ঠিক আছে কিনা check করে
```
`../tayef-experiments`-এ দুটো পরিবর্তন করা হয়েছে: official repo খোঁজার path ঠিক করা হয়েছে (`../unzipped/ple`),
আর `task_catalog.csv`-এ deliverable_type ও key_risks auto-fill করা হয়েছে।

## আপনাকে যা করতে হবে (এগুলো আমি করতে পারিনি)

1. **Docker Desktop install করুন।** এতে আপনার Mac-এর password লাগে, তাই আমি করতে পারিনি।
   ```bash
   brew install --cask docker-desktop
   open -a Docker
   ```
   তারপর Settings > Resources-এ গিয়ে ৮টা CPU আর যত বেশি সম্ভব memory দিন (১২ GB বা তার বেশি)।
2. **Hugging Face:** সাইন ইন করে
   https://huggingface.co/datasets/google/physical-engineerings-last-exam পেজে dataset-এর terms accept করুন।
   তারপর https://huggingface.co/settings/tokens থেকে একটা Read token বানান, আর
   `../unzipped/ple/local.env` file-এ `HF_TOKEN=` লাইনের পরে token-টা বসান।
3. **Model access:** নিচের যেকোনো একটা উপায়ে।
   - (সহজ, বিনামূল্যে) https://aistudio.google.com থেকে Gemini API key নিন। তারপর `local.env`-এ
     `GEMINI_API_KEY=...` লিখুন এবং run করার সময় `--model studio-flash` দিন। এটা শুধু local run-এর জন্য।
   - (Submission-এর model) Google Cloud project, `gcloud auth application-default login`, তারপর
     `kit/model_proxy/start.sh` চালিয়ে `MODEL_PROXY_URL` আর `MODEL_PROXY_KEY` সেট করুন। খরচ আপনার GCP account-এ যাবে।
4. **Prices:** Kaggle forum-এর "Model Pricing Clarification" post থেকে দাম নিয়ে
   `../tayef-experiments/config/prices.yaml` file-এ বসান।
5. **Full run-এর machine:** এই Mac-এ full ২৯টা task চালানো ধীর, আর disk-ও যথেষ্ট নেই (`experiments/PLAN.md` দেখুন)।
   Team-এর কারো Linux PC বা একটা cloud VM (১৬ vCPU, ৬৪ GB RAM, ৪০০ GB disk) ঠিক করুন।
6. **Yousuf/Rafi-কে জিজ্ঞেস করুন:** team-এর মূল harness কোনটা হবে? এই harness experiment-এর জন্য।
   Team যদি এটাই submit করে, তাহলে GitHub-এ (TAYEF082 বা team account-এ) push করতে হবে।
7. `harness/`-এর git author email আপাতত `TAYEF082@users.noreply.github.com` দেওয়া আছে।
   GitHub-এ আপনার আসল noreply email আলাদা হলে বদলে নিন:
   `git -C harness config user.email "<your email>"`

সব ঠিক আছে কিনা দেখতে:
```bash
bash preflight.sh            # TODO-গুলো 0 হলে run শুরু করা যাবে
bash preflight.sh --online   # Hugging Face access-ও check করবে
```

## প্রতিটা run-এর পরে যা করবেন

```bash
uv run experiments/run_experiment.py --list
uv run experiments/run_experiment.py E0-baseline --model primary --tasks smoke     # প্রথম test run
uv run experiments/run_experiment.py E0-baseline --model primary --tasks full
# failures.csv-এ failure_code লিখুন, তারপর:
(cd ../tayef-experiments && uv run scripts/report.py && uv run scripts/make_figures.py --exp E0-baseline)
uv run writeup/render_writeup.py
```

## সততার নিয়ম
- Writeup-এর প্রতিটা সংখ্যা `render_writeup.py` থেকে আসবে, হাতে টাইপ করা চলবে না।
- `demo/`-এর data সম্পূর্ণ synthetic। এই data কখনো Writeup-এ যাবে না।
- quick set (৮টা task) শুধু screening-এর জন্য। "dev score" হিসেবে শুধু full run-এর সংখ্যা লিখবেন।
