# Smotly.ai - AI-Powered LaTeX Report Generator

Smotly.ai is a full-stack SaaS platform that leverages AI to generate professional, publication-ready LaTeX documents. Users can create projects, upload research resources, select templates, and let the AI engine produce formatted LaTeX code that compiles to downloadable PDF, DOCX, and ZIP files.

## Tech Stack

### Frontend
- **Framework:** Next.js 16 (App Router) with Turbopack
- **Styling:** Tailwind CSS v4 with custom design tokens
- **Editor:** Monaco Editor (VS Code-quality LaTeX editing)
- **State Management:** Zustand with persistence
- **HTTP Client:** Axios with JWT interceptors
- **Icons:** Heroicons v2
- **Notifications:** react-hot-toast

### Backend
- **Framework:** FastAPI (Python 3.11+)
- **ORM:** SQLAlchemy 2.0 with async support
- **Database:** SQLite (development) / PostgreSQL (production)
- **Authentication:** JWT with refresh tokens (python-jose, passlib, bcrypt)
- **AI Integration:** Groq API (Llama 3.3 70B) with context-aware generation
- **PDF Generation:** ReportLab with table and list formatting
- **File Storage:** Local (development) / S3/MinIO (production)

### AI Features
- **Context-Aware Generation:** AI understands project structure, existing content, and resources
- **Multiple Instruction Types:** Generate, Modify, Fix, Expand, Create File, Delete File
- **Smart Content Insertion:** Inserts content before `\end{document}`, never duplicates preamble
- **Project Analysis:** Detects duplicate sections, missing files, formatting issues
- **Web Image Search:** Finds and downloads relevant images from Unsplash

## Project Structure

```
smotly.ai/
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── auth.py          # Register, Login, Token refresh
│   │   │   │   ├── users.py         # User profile management
│   │   │   │   ├── projects.py      # Project CRUD, Resources, Files
│   │   │   │   ├── templates.py     # Template library, Upload ZIP/.tex
│   │   │   │   └── generations.py   # AI generation, PDF/DOCX/ZIP download
│   │   │   └── api.py
│   │   ├── core/
│   │   │   ├── config.py            # Settings from .env
│   │   │   ├── security.py          # Password hashing, JWT tokens
│   │   │   └── dependencies.py      # Auth middleware
│   │   ├── db/
│   │   │   └── base.py              # Async engine, session, Base model
│   │   ├── models/
│   │   │   ├── user.py
│   │   │   ├── project.py
│   │   │   ├── resource.py
│   │   │   ├── template.py
│   │   │   ├── generation.py
│   │   │   └── project_file.py
│   │   ├── services/
│   │   │   ├── ai_service.py        # AI generation service
│   │   │   ├── ai_agent.py          # Intelligent AI agent (future)
│   │   │   └── latex_compiler.py    # PDF/DOCX compilation
│   │   └── main.py                  # FastAPI app entry point
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── auth/
│   │   │   │   ├── login/page.tsx
│   │   │   │   └── register/page.tsx
│   │   │   ├── dashboard/
│   │   │   │   ├── projects/
│   │   │   │   │   ├── page.tsx              # Projects list
│   │   │   │   │   ├── new/page.tsx          # Create project
│   │   │   │   │   └── [id]/
│   │   │   │   │       ├── page.tsx          # Project detail
│   │   │   │   │       └── editor/page.tsx   # LaTeX editor
│   │   │   │   ├── templates/
│   │   │   │   │   ├── page.tsx              # Template library
│   │   │   │   │   └── upload/page.tsx       # Upload template
│   │   │   │   ├── documents/page.tsx
│   │   │   │   ├── settings/page.tsx
│   │   │   │   ├── billing/page.tsx
│   │   │   │   ├── analytics/page.tsx
│   │   │   │   └── help/page.tsx
│   │   │   └── layout.tsx
│   │   ├── components/
│   │   │   ├── layout/
│   │   │   │   ├── DashboardLayout.tsx
│   │   │   │   └── Navbar.tsx
│   │   │   ├── ui/
│   │   │   │   ├── Button.tsx
│   │   │   │   ├── Input.tsx
│   │   │   │   └── Card.tsx
│   │   │   └── auth/
│   │   │       ├── AuthGuard.tsx
│   │   │       └── AuthInitializer.tsx
│   │   ├── services/
│   │   │   └── api.ts               # Axios instance with interceptors
│   │   ├── store/
│   │   │   └── authStore.ts         # Zustand auth store
│   │   └── lib/
│   │       └── utils.ts             # Utility functions
│   ├── package.json
│   └── tailwind.config.ts
└── docker-compose.yml
```

## Getting Started

### Prerequisites
- Python 3.11+
- Node.js 20+
- npm or yarn
- MiKTeX (optional, for local PDF compilation)
- Groq API Key (for AI features)

### Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

pip install -r requirements.txt

# Create .env file
echo "DATABASE_URL=sqlite+aiosqlite:///./smotly.db
SECRET_KEY=your-secret-key
AI_PROVIDER=groq
AI_MODEL=llama-3.3-70b-versatile
GROQ_API_KEY=your-groq-api-key" > .env

# Start backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install

# Create .env.local
echo "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1" > .env.local

# Start frontend
npm run dev
```

### Access the Application

- **Frontend:** http://localhost:3000
- **API Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

## Core Features

### 1. Project Management
- Create, read, update, delete projects
- Upload and manage project files with folder structure
- Initialize projects from system or custom templates
- Export projects as ZIP for Overleaf

### 2. AI-Powered LaTeX Editor
- Monaco Editor with LaTeX syntax highlighting
- Split view (Code + PDF Preview)
- AI Assistant panel with quick actions
- Context-aware content generation
- File browser with folder support
- Auto-save functionality

### 3. Template System
- Pre-built templates (IEEE, APA, ACM, Corporate, Thesis)
- Upload custom templates as ZIP, .tex file, or paste code
- Smart template detection from ZIP files
- Placeholder system: `##TITLE##`, `##AUTHOR##`, `##ABSTRACT##`, `##CONTENT##`

### 4. AI Generation
- Generate complete LaTeX documents
- Modify existing content (titles, sections)
- Fix LaTeX errors automatically
- Expand sections with more detail
- Create and manage project files
- Web image search and download

### 5. Document Compilation & Download
- PDF generation with professional formatting
- Tables, lists, and sections properly rendered
- DOCX export for Microsoft Word
- ZIP export with all project files
- Overleaf integration for perfect PDF compilation

### 6. User Management
- JWT authentication with refresh tokens
- User profile management
- Tier-based access (Free, Pro, Enterprise)
- Settings (notifications, security, appearance)

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login user |
| POST | `/api/v1/auth/refresh` | Refresh access token |

### Projects
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/projects` | List user projects |
| POST | `/api/v1/projects` | Create project |
| GET | `/api/v1/projects/{id}` | Get project details |
| PUT | `/api/v1/projects/{id}` | Update project |
| DELETE | `/api/v1/projects/{id}` | Delete project |

### Project Files
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/projects/{id}/files` | List project files |
| POST | `/api/v1/projects/{id}/files` | Create file |
| PUT | `/api/v1/projects/{id}/files/{fid}` | Update file content |
| DELETE | `/api/v1/projects/{id}/files/{fid}` | Delete file |
| POST | `/api/v1/projects/{id}/init-from-template` | Initialize from template |

### Resources
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/projects/{id}/resources` | List resources |
| POST | `/api/v1/projects/{id}/resources` | Add resource |
| DELETE | `/api/v1/projects/{id}/resources/{rid}` | Delete resource |

### Templates
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/templates` | List all templates |
| GET | `/api/v1/templates/system` | List system templates |
| POST | `/api/v1/templates/upload` | Upload template file |
| POST | `/api/v1/templates/upload-zip` | Upload template ZIP |
| POST | `/api/v1/templates/create` | Create template from code |
| POST | `/api/v1/templates/seed` | Seed default templates |
| DELETE | `/api/v1/templates/{id}` | Delete custom template |

### Generations
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/generations/generate/{id}` | Generate LaTeX with AI |
| GET | `/api/v1/generations/project/{id}` | List project generations |
| POST | `/api/v1/generations/download-pdf/{id}` | Download compiled PDF |
| POST | `/api/v1/generations/download-docx/{id}` | Download DOCX |
| POST | `/api/v1/generations/download-zip/{id}` | Download project ZIP |
| GET | `/api/v1/generations/download/{id}` | Download generation file |

## Environment Variables

### Backend (.env)
```env
DATABASE_URL=sqlite+aiosqlite:///./smotly.db
SECRET_KEY=your-secret-key-here
AI_PROVIDER=groq
AI_MODEL=llama-3.3-70b-versatile
GROQ_API_KEY=gsk_your_groq_api_key_here
GEMINI_API_KEY=your_gemini_key_here
```

### Frontend (.env.local)
```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

## Key Design Decisions

1. **AI in Editor Only:** Content generation happens exclusively inside the editor, not as standalone generations. This ensures AI understands the full project context.

2. **Template Placeholder System:** Templates use `##PLACEHOLDER##` syntax that gets replaced during generation. Custom templates work by simply including these placeholders.

3. **Smart Content Insertion:** AI-generated content is always inserted before `\end{document}` to maintain valid LaTeX structure.

4. **Auto-Save:** File changes are automatically saved after 2 seconds of inactivity.

5. **Overleaf Integration:** For perfect PDF compilation with complex documents, the "Export to Overleaf" feature downloads a ZIP and opens Overleaf.

## Known Limitations

1. **PDF Compilation:** The built-in compiler uses ReportLab for basic formatting. For complex LaTeX with images, custom classes, or advanced packages, use the Overleaf export feature.

2. **Image Support:** Images in the preview are placeholders. The compiler can include images when using local pdflatex or Overleaf.

3. **Custom LaTeX Macros:** Heavy custom macros may not render perfectly in the built-in compiler. Overleaf handles these correctly.

## Future Roadmap

- [ ] Real-time collaboration (multi-user editing)
- [ ] Version history and diff view
- [ ] Git integration for projects
- [ ] More AI providers (Claude, GPT-4)
- [ ] Advanced image generation with DALL-E
- [ ] Citation management with Zotero integration
- [ ] Mobile-responsive editor
- [ ] Team workspaces
- [ ] API rate limiting and usage analytics

## License

MIT License - See LICENSE file for details.

## Support

For issues, feature requests, or contributions:
- GitHub Issues: [repository-url]/issues
- Email: support@smotly.ai

---

Built using Next.js, FastAPI, and AI
