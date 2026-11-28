# Frontend – Interface web de Tsenako

Interface React des trois espaces de l'application : **client** (chat avec l'assistant, « Mes commandes », historique), **agent** (file des escalades, conversations prises en charge) et **administrateur** (journal des conversations, statistiques, utilisateurs), plus la page d'accueil publique.

L'installation complète du projet (Rasa, backend, Docker, comptes de démo) est décrite dans le [README de la racine](../README.md).

## Commandes

```bash
npm install      # dépendances
npm run dev      # serveur de développement : http://localhost:5173
npm test         # tests Vitest
npm run lint     # ESLint
npm run build    # vérification TypeScript + build de production dans dist/
```

Le backend doit tourner sur `http://localhost:8000` pour se connecter et discuter.

## Configuration

Vite lit le fichier `.env` de la **racine du dépôt** (`envDir` dans `vite.config.ts`), partagé avec le backend :

| Variable | Défaut | Rôle |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8000/api` | Adresse de l'API REST |
| `VITE_WS_URL` | `ws://localhost:8000/ws` | Adresse du WebSocket temps réel |

Ces valeurs sont figées dans le bundle au moment du build. L'image Docker utilise des chemins relatifs (`/api`, `/ws`) : nginx les transmet au backend, et `resolveWsUrl` (`src/lib/ws.ts`) complète `/ws` avec l'hôte de la page, ce qui permet d'ouvrir l'application depuis un autre appareil du réseau local sans rebuild.

## Technologies

React 19, TypeScript, Vite, Tailwind CSS 4, shadcn/ui, React Router, TanStack Query (données serveur), Zustand (session persistée), Axios, React Hook Form + Zod (formulaires), Recharts (statistiques), Vitest + Testing Library.

## Organisation de `src/`

| Dossier | Contenu |
|---|---|
| `features/` | Pages par espace : `public/`, `auth/`, `client/`, `agent/`, `admin/`, `profile/` |
| `components/` | `ui/` (composants shadcn), `chat/` (fenêtre de discussion), `auth/` (routes protégées), `layout/` |
| `lib/` | Client Axios, client WebSocket avec reconnexion, appels d'API par domaine |
| `hooks/` | `use-websocket`, `use-auth-session`… |
| `stores/` | Store Zustand de la session |
| `types/`, `schemas/` | Types partagés, schémas Zod |
| `data/` | Catalogue de la vitrine et thèmes de l'assistant |

## Docker

`Dockerfile` construit l'application avec Node, puis la sert avec nginx (`docker/nginx.conf`) : fichiers statiques, renvoi de toute route inconnue vers `index.html`, proxy de `/api` et `/ws` vers le backend, limite de 5 tentatives de connexion par minute et par IP, et journal d'accès sans query string (le jeton du WebSocket n'y apparaît pas). Lancement avec le reste du projet : `docker compose up --build` à la racine.
