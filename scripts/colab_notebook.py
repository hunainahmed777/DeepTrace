"""Build the portable notebook using plain notebook v4 JSON."""
import json
from pathlib import Path
cells=[]
def md(s):cells.append(dict(cell_type="markdown",metadata={},source=s.splitlines(True)))
def code(s):cells.append(dict(cell_type="code",execution_count=None,outputs=[],metadata={},source=s.splitlines(True)))
md("# DeepTrace · T4 evaluation\nChoose a GPU runtime. Upload the submission ZIP. Use a Hugging Face account with approved DF26 access. The notebook uses the same repository modules as the desktop application.")
code("""from google.colab import files
from pathlib import Path
import zipfile, os
archive = next(iter(files.upload()))
with zipfile.ZipFile(archive) as z:
    root = Path('/content/deeptrace').resolve()
    for item in z.namelist():
        assert (root/item).resolve().is_relative_to(root)
    z.extractall(root)
os.chdir(next(root.rglob('requirements.txt')).parent)
os.chmod('scripts/model_setup.sh', 0o755)""")
code("""%pip install -q -r requirements.txt
import torch
assert torch.cuda.is_available(), 'Select a GPU runtime'
print(torch.__version__, torch.cuda.get_device_name())
assert 'T4' in torch.cuda.get_device_name(), 'Use a T4 for the proposal comparison'""")
code("""from huggingface_hub import notebook_login
notebook_login()""")
code("""from backend.dataset import prepare, validate
print('Prepared', prepare())
print('Validated', validate())
import subprocess
subprocess.run(['bash','scripts/model_setup.sh'],check=True)""")
md("## Final 200-video evaluation on T4\nThe adjusted local CPU scaling study uses 10 real and 10 open-weight generated clips. Here the full fixed 100 + 100 subset is evaluated on the T4. Save the detection output before the longer optional performance study. Failed clips remain in the export with coverage reported.")
code("""import sys, json, shutil
subprocess.run([sys.executable,'-m','scripts.t4_evaluation'],check=True)
files.download('artifacts/t4-evaluation/evaluation.json')
files.download('artifacts/t4-evaluation/videos.csv')""")
md("## Optional repeated GPU performance study\nA warm-up forward pass precedes each independent trial. The full run compares the sequential CPU baseline on this Colab host with frame batches of 1, 8, 16 and 32. Keep the runtime connected until export.")
code("""import sys
subprocess.run([sys.executable,'-m','scripts.experiment','--mode','CUDA GPU','--subset','200','--batches','1','8','16','32','--repeats','3','--output','artifacts/t4/benchmark.json'],check=True)""")
code("""import json, shutil
report = json.loads(Path('artifacts/t4/benchmark.json').read_text())
for run in report['runs']:
    print(run['mode'], run['batch'], run['seconds'], run['sd'], run['auroc'])
files.download('artifacts/t4/benchmark.json')
files.download(shutil.make_archive('/content/deeptrace-t4-results','zip','artifacts/t4'))""")
md("Open Results → Import benchmark in the local application and select the JSON file. The ZIP contains the summary CSV and figures. Downloaded DF26 clips stay in the runtime.")
Path("notebooks/DeepTrace_T4.ipynb").write_text(json.dumps(dict(nbformat=4,nbformat_minor=4,metadata=dict(kernelspec=dict(name="python3",display_name="Python 3"),accelerator="GPU",colab=dict(gpuType="T4")),cells=cells),indent=1))
