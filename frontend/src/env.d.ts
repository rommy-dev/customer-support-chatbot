/// <reference types="vite/client" />

// Variables d'environnement lues dans le .env à la racine du projet (voir vite.config.ts).
interface ImportMetaEnv {
  readonly VITE_API_URL?: string
  readonly VITE_WS_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
