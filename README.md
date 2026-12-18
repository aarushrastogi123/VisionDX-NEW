# 👁️ VisionDX

![Animated VisionDX preview showing an illustrated retinal scan and seven class-score bars](docs/visiondx-animated-preview.svg)

[![Next.js](https://img.shields.io/badge/Next.js-111827?style=for-the-badge&logo=nextdotjs&logoColor=white)](visiondx-new/package.json)
[![PyTorch](https://img.shields.io/badge/PyTorch-b83825?style=for-the-badge&logo=pytorch&logoColor=white)](visiondx-new/ml-backend/app.py)
[![FastAPI](https://img.shields.io/badge/FastAPI-007b73?style=for-the-badge&logo=fastapi&logoColor=white)](visiondx-new/ml-backend/app.py)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-385e92?style=for-the-badge&logo=postgresql&logoColor=white)](visiondx-new/prisma/schema.prisma)

**VisionDX turns a retinal fundus image into a predicted class, a confidence score, and a chart of all seven class scores.** It combines a PyTorch ResNet-50 model with a FastAPI service and a Next.js interface.

[Preview the frontend](https://visiondx.vercel.app/) · [Run a prediction locally](#-run-a-prediction-locally) · [See offline evaluation](#-offline-evaluation)

> **📌 Deployment and data availability**  
> The Next.js frontend is live on Vercel. The FastAPI backend runs locally, so the hosted site showcases the interface. To generate predictions, run the local backend. The training and evaluation datasets and sample retinal images are not included in this repository. The animation above is an illustration.

## 🔍 What you can explore

- 🩻 **Image classification.** See how the model scores age-related macular degeneration, cataract, diabetic retinopathy, glaucoma, hypertensive retinopathy, normal fundus, and pathological myopia.
- 🗂️ **Prediction history.** Sign in to save and revisit your five most recent results.
- ⚡ **Inference API.** Use the frontend to authorize a single image upload and inspect the returned class scores.

## 📊 Offline evaluation

![Evaluation pipeline from training split to checkpoint selection to test split](docs/visiondx-evaluation-motion.svg)

| Metric | Reported result |
| --- | ---: |
| Test accuracy | **96.93%** |
| Weighted test F1 | **96.94%** |
| Best validation accuracy | **91.45%** |
| Training images | 55,446 |
| Test images | 1,236 |

The checkpoint was selected using validation accuracy. These results describe the project’s dataset splits. VisionDX is for educational use. Consult a qualified clinician for medical decisions.

## 🧩 How it works

![Inference workflow from image upload to classification to class scores](docs/visiondx-workflow-motion.svg)

```mermaid
flowchart LR
    Upload["Next.js upload"] --> API["FastAPI preprocessing"]
    API --> Model["PyTorch ResNet-50"]
    Model --> Chart["Class-score chart"]
    Chart -->|Save result| History["Prisma and PostgreSQL"]
```

[Inference service](visiondx-new/ml-backend/app.py) · [Upload interface](visiondx-new/app/components/ImageUpload.tsx) · [Database schema](visiondx-new/prisma/schema.prisma)

## 🚀 Run a prediction locally

![Local quickstart from starting FastAPI to uploading an image and reading scores](docs/visiondx-local-motion.svg)

1. Clone the repository and create a Python virtual environment.

   ```bash
   git clone https://github.com/aarushrastogi123/VisionDX-NEW.git
   cd VisionDX-NEW/visiondx-new/ml-backend
   python -m venv .venv
   ```

2. Activate it with `source .venv/bin/activate` on macOS or Linux, or `.\.venv\Scripts\Activate.ps1` in Windows PowerShell. Check that the model checkpoint is at `models/visiondx_resnet50_best.pth`, then start the API.

   ```bash
   python -m pip install -r requirements.txt
   python -c "import secrets; open('../.env.local','x').write('INFERENCE_SECRET='+secrets.token_hex(32)+'\n')"
   python app.py
   ```

3. Check [backend health](http://127.0.0.1:8001/health) and start the frontend below. Upload only images you have permission to use. See [backend setup](visiondx-new/ml-backend/README.md) if you already have an environment file.

<details>
<summary>Run the Next.js app with accounts and prediction history</summary>

From the checkout root, open a second terminal. Run `cd visiondx-new` and `npm install`. Create a `.env` file in that directory with your PostgreSQL connection string and a locally generated JWT secret.

```dotenv
DATABASE_URL="postgresql://USER:PASSWORD@localhost:5432/visiondx"
JWT_SECRET="replace-with-a-long-random-secret"
```

```bash
npx prisma db push
npx prisma generate
npm run dev
```

Open [http://localhost:4317](http://localhost:4317) to try the upload flow.
Both the local and deployed pages send inference requests to the browser's
own computer at 127.0.0.1:8001. Each user needs a running local backend.

</details>

## ⭐ Follow VisionDX

If VisionDX helped you see how a PyTorch model fits into a web app, **give the repo a star** to follow updates. If you hit a setup snag or have feedback on the results screen, [open an issue](https://github.com/aarushrastogi123/VisionDX-NEW/issues/new).

Built by [Aarush Rastogi](https://github.com/aarushrastogi123).
