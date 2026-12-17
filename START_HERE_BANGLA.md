# Rini — শুরু করার সহজ নির্দেশনা

নতুন কোনো Python package বা tool লাগবে না। Python 3.11 বা তার পরের version
থাকলেই হবে।

## একবারে সব local কাজ চালানো — সবচেয়ে সহজ পদ্ধতি

1. File Explorer-এ `start -up project` folder খোলো।
2. `RUN_PROJECT` নামের file-টি খুঁজে double-click করো।
3. কালো window-তে কাজ চলবে। শেষে ফলাফল পড়ে যেকোনো key চাপলে window বন্ধ হবে।

যদি `RUN_PROJECT` file না দেখো বা double-click-এ না চলে, address bar-এ ক্লিক
করে `powershell` লিখে Enter চাপো, তারপর এই command চালাও:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run_all.ps1
   ```

Scriptটি planning এবং optimizer handoff examples, ২৩টি regression test,
public-task evaluation এবং scaling profile চালাবে। কোনো ধাপে error হলে সেই
ধাপের নামসহ থেমে যাবে। সব শেষ হলে
`All local project steps finished.` দেখাবে।

## শুধু planner demo চালাতে

```powershell
python .\examples\basic_plan.py
```

## GitHub-এর অবস্থা

Planner code local-এ প্রস্তুত। Team repo-তে push করতে GitHub user `Rini-123`-এর
write access দরকার। Access পাওয়ার আগে বারবার push চেষ্টা কোরো না।
