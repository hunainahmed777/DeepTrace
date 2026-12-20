import {defineConfig} from '@playwright/test'
import {existsSync} from 'node:fs'
const browser=process.env.CHROMIUM_PATH||(existsSync('/opt/brave.com/brave/brave')?'/opt/brave.com/brave/brave':undefined)
export default defineConfig({testDir:'./tests',workers:1,timeout:45000,use:{baseURL:'http://127.0.0.1:8973',launchOptions:{executablePath:browser,args:['--disable-dev-shm-usage']}},webServer:{command:'../.venv/bin/python -m uvicorn backend.api:app --host 127.0.0.1 --port 8973',cwd:'.',url:'http://127.0.0.1:8973/api/status',env:{PYTHONPATH:'..',DEEPTRACE_DATA:'/tmp/deeptrace-browser-fixtures',OPENBLAS_NUM_THREADS:'1'},reuseExistingServer:false}})
