Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned

cd "D:\Projects\PersonalProjects\danube-dataflow"

& "C:\Users\edrag\AppData\Local\pypoetry\Cache\virtualenvs\danube-dataflow-5szt1iQk-py3.12\Scripts\python.exe" `
  -m app.orchestration.run_daily_pipeline `
  > "D:\Projects\PersonalProjects\danube-dataflow\scheduler_test.log" 2>&1