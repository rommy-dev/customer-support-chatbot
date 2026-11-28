---
name: Tsenako
description: Boutique en ligne malgache (prix en Ariary) mise en scène comme un lancement produit, avec un assistant de service client montré au travail.
colors:
  background: "oklch(0.968 0.003 260)"
  foreground: "oklch(0.16 0.012 260)"
  surface: "oklch(1 0 0)"
  primary: "oklch(0.16 0.012 260)"
  primary-foreground: "oklch(0.985 0.002 260)"
  secondary: "oklch(0.925 0.004 260)"
  muted: "oklch(0.935 0.004 260)"
  muted-foreground: "oklch(0.46 0.012 260)"
  accent: "oklch(0.905 0.175 101)"
  accent-strong: "oklch(0.86 0.18 96)"
  accent-foreground: "oklch(0.16 0.012 260)"
  success: "oklch(0.52 0.13 152)"
  destructive: "oklch(0.56 0.21 27)"
  border: "oklch(0.9 0.005 260)"
  input: "oklch(0.88 0.005 260)"
  ring: "oklch(0.45 0.03 260)"
  ink: "oklch(0.13 0.012 262)"
  ink-raised: "oklch(0.2 0.014 262)"
  ink-foreground: "oklch(0.97 0.003 260)"
  ink-muted: "oklch(0.74 0.012 260)"
  ink-border: "oklch(1 0 0 / 14%)"
typography:
  display:
    fontFamily: "'Urbanist Variable', ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(2.75rem, 6.2vw, 5.25rem)"
    fontWeight: 600
    lineHeight: 0.98
    letterSpacing: "-0.035em"
    fontFeature: "ss01"
  headline:
    fontFamily: "'Urbanist Variable', ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(2.25rem, 4.5vw, 3.5rem)"
    fontWeight: 600
    lineHeight: 1.02
    letterSpacing: "-0.03em"
  headline-sm:
    fontFamily: "'Urbanist Variable', ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(2rem, 4vw, 3rem)"
    fontWeight: 600
    lineHeight: 1.05
    letterSpacing: "-0.03em"
  title:
    fontFamily: "'Urbanist Variable', ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.875rem"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  title-sm:
    fontFamily: "'Urbanist Variable', ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 600
    lineHeight: 1.375
  body-lg:
    fontFamily: "'Urbanist Variable', ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 400
    lineHeight: 1.625
  body:
    fontFamily: "'Urbanist Variable', ui-sans-serif, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  price:
    fontFamily: "'Urbanist Variable', ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 600
    lineHeight: 1.4
    fontFeature: "tnum"
  label:
    fontFamily: "'Urbanist Variable', ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 500
    lineHeight: 1.4
  caption:
    fontFamily: "'Urbanist Variable', ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 500
    lineHeight: 1.33
  wordmark:
    fontFamily: "'Urbanist Variable', ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.35rem"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "-0.03em"
rounded:
  sm: "4.8px"
  md: "6.4px"
  lg: "8px"
  xl: "11.2px"
  2xl: "14.4px"
  full: "9999px"
spacing:
  gutter-mobile: "16px"
  gutter-tablet: "24px"
  gutter-desktop: "32px"
  container: "80rem"
  nav-height: "64px"
  section-y: "96px"
  section-y-lg: "128px"
  block: "48px"
  stack: "24px"
  grid-gap: "40px"
  tile-gap-x: "24px"
  tile-gap-y: "40px"
  rayon-gap: "80px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.primary-foreground}"
    rounded: "{rounded.lg}"
    typography: "{typography.label}"
    height: "32px"
    padding: "0 10px"
  button-primary-xl:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.primary-foreground}"
    rounded: "{rounded.lg}"
    height: "48px"
    padding: "0 24px"
  button-accent:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-foreground}"
    rounded: "{rounded.lg}"
    height: "48px"
    padding: "0 24px"
  button-accent-hover:
    backgroundColor: "{colors.accent-strong}"
    textColor: "{colors.accent-foreground}"
  button-inverse:
    backgroundColor: "{colors.ink-foreground}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    height: "48px"
    padding: "0 24px"
  button-ink-outline:
    textColor: "{colors.ink-foreground}"
    rounded: "{rounded.lg}"
    height: "48px"
    padding: "0 24px"
  button-outline:
    backgroundColor: "{colors.background}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.lg}"
    height: "48px"
    padding: "0 24px"
  button-outline-hover:
    backgroundColor: "{colors.muted}"
  badge-accent:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-foreground}"
    rounded: "{rounded.full}"
    typography: "{typography.caption}"
    height: "20px"
    padding: "2px 8px"
  badge-default:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.primary-foreground}"
    rounded: "{rounded.full}"
    typography: "{typography.caption}"
    height: "20px"
    padding: "2px 8px"
  product-tile-media:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.xl}"
  rayon-chip:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.full}"
    typography: "{typography.label}"
    height: "36px"
    padding: "0 16px"
  theme-chip:
    textColor: "{colors.ink-foreground}"
    rounded: "{rounded.full}"
    typography: "{typography.label}"
    height: "36px"
    padding: "0 16px"
  chat-panel:
    backgroundColor: "{colors.ink-raised}"
    textColor: "{colors.ink-foreground}"
    rounded: "{rounded.2xl}"
  chat-bubble-user:
    backgroundColor: "{colors.ink-foreground}"
    textColor: "{colors.ink}"
    rounded: "{rounded.2xl}"
    padding: "10px 16px"
  navbar:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.ink-foreground}"
    height: "64px"
---

# Design System: Tsenako

## Overview

**Creative North Star : « L'étal sous le projecteur »**

Tsenako (« mon marché ») se présente comme une page de lancement produit, pas comme un gabarit e-commerce. Deux matières alternent sur toute la page : la **scène** (encre bleu-nuit, balayée par un faisceau de lumière blanche, où vivent le hero, la section assistant, la navbar et le pied de page) et la **vitrine** (gris très clair, plat, sans ombre, où des tuiles blanches portent les produits ; elle accueille le catalogue et les sections de conversion). Les produits ne sont jamais posés dans des cartes ombrées : ils sont détourés par la lumière elle-même, grâce au fondu `multiply` de photos à fond blanc pur.

Un seul jaune citron traverse ce monde neutre teinté bleu (hue 260). En aplat, il ne désigne que l'action principale de chaque vue et les promotions, plus le carré du logotype. Tous les autres signaux (soulignement actif, icônes, pastilles, flèches) restent en lumière sur la scène et en encre sur la vitrine. La typographie est une seule famille, Urbanist, serrée et lourde en display, calme en texte. Les boutons sont des rectangles à rayon modéré (8px), blancs sur la scène, encre sur la vitrine.

Le mouvement est sobre et utile : fondu et courte montée en ease-out exponentiel, une seule séquence signature (la conversation d'exemple qui se rejoue en boucle dès son entrée dans l'écran), tout désactivé sous `prefers-reduced-motion`. La densité est aérée sur desktop, pensée d'abord pour le mobile (la plupart des clients arrivent sur téléphone).

**Key Characteristics:**
- Alternance scène encre / vitrine claire, section par section.
- Photos produit à fond blanc pur fondues dans la lumière ou dans la tuile blanche (`mix-blend-mode: multiply`).
- Neutres froids teintés bleu-nuit, un seul accent jaune citron, réservé à l'action principale et aux promotions.
- Urbanist Variable seule, display serré (−0.03 à −0.035em), chiffres tabulaires pour les prix.
- Vitrine plate : aucune ombre sur fond clair ; la profondeur n'existe que sur la scène.
- L'assistant est montré comme un outil de conversation (bulles), jamais comme une IA générative.
- Mouvement : fondu + montée courte, `ease-out-expo`, coupé en mouvement réduit.

## Colors

Une palette froide quasi monochrome (neutres OKLCH teintés bleu-nuit, hue 260-262) relevée par un unique jaune citron. Les valeurs OKLCH du frontmatter sont la source de vérité (`frontend/src/index.css`).

### Primary
- **Encre d'imprimerie** (`primary`, oklch(0.16 0.012 260)) : boutons principaux non commerciaux sur fond clair (« Aller à mon espace »), badge « Populaire », texte courant (`foreground` a la même valeur). Sur la vitrine, c'est aussi la couleur des petits signaux : pastille « Plus que N en stock », puces carrées des moyens de paiement.

### Secondary
- **Gris étal** (`secondary`, oklch(0.925 0.004 260)) : boutons secondaires. Il ne porte jamais d'information à lui seul.

### Tertiary
- **Jaune citron** (`accent`, oklch(0.905 0.175 101)) : l'accent de marque, en aplat uniquement. Bouton de l'action principale de chaque vue ou groupe d'actions (« Créer un compte » dans la navbar et en bas de page, « Ouvrir l'assistant », « Mon espace »), badge de remise (`−21 %`), carré du logotype. Aussi : sélection de texte et lien d'évitement au focus.
- **Jaune citron soutenu** (`accent-strong`, oklch(0.86 0.18 96)) : survol des boutons `accent`, rien d'autre.

### Neutral
- **Gris vitrine** (`background`, oklch(0.968 0.003 260)) : fond des pages, de la section catalogue, de sa barre de rayons collante et des sections de conversion.
- **Blanc tuile** (`surface`, oklch(1 0 0)) : tuiles produit et puces de rayon posées sur le gris vitrine ; la photo à fond blanc s'y fond entièrement. `card` et `popover` partagent cette valeur.
- **Gris doux** (`muted`, oklch(0.935 0.004 260)) : survol des boutons `outline` et `ghost`, et de tout élément de menu ou de liste.
- **Gris légende** (`muted-foreground`, oklch(0.46 0.012 260)) : descriptions, sous-titres, ancien prix barré, compteurs.
- **Filet** (`border`, oklch(0.9 0.005 260)) et **Champ** (`input`, oklch(0.88 0.005 260)) : séparateurs, contour des puces de rayon, contours de champs.
- **Anneau de focus** (`ring`, oklch(0.45 0.03 260)) : contour de focus clavier sur la vitrine (2px, décalage 3px).
- **Vert disponible** (`success`, oklch(0.52 0.13 152)) : pastille « En stock » uniquement.
- **Rouge erreur** (`destructive`, oklch(0.56 0.21 27)) : erreurs de formulaire, actions destructives.

### Scène (ink)
- **Encre de scène** (`ink`, oklch(0.13 0.012 262), ≈ `#06080d` déclaré en `theme-color`) : fond du hero, de la section assistant, de la navbar une fois la page défilée, du pied de page.
- **Encre relevée** (`ink-raised`, oklch(0.2 0.014 262)) : panneau de conversation posé sur la scène ; rail de la barre de défilement sur encre.
- **Lumière** (`ink-foreground`, oklch(0.97 0.003 260)) : texte sur la scène, bouton `inverse`, bulles du client, et tous les signaux sur encre : soulignement actif de la navbar, icônes des capacités, avatar de l'assistant, ligne d'escalade.
- **Lumière voilée** (`ink-muted`, oklch(0.74 0.012 260)) : texte secondaire et liens au repos sur la scène.
- **Filet de scène** (`ink-border`, blanc à 14 %) : contours et séparateurs sur la scène, contour des puces de thèmes.

Les éléments `.bg-ink` et `.hero-stage` déclarent `color-scheme: dark`, et la barre de défilement est teintée (`scrollbar-color` : oklch(0.72 0.01 260) sur `background` pour la page, oklch(0.45 0.012 260) sur `ink-raised` sur la scène). Le thème `.dark` existe pour les espaces connectés (il remappe `background` sur `ink` et `ring` sur `accent`), mais les surfaces publiques utilisent explicitement les jetons `ink-*` : la scène est un choix de composition, pas un mode sombre.

### Named Rules
**La règle du citron unique.** Le jaune n'existe qu'en aplat, et seulement pour trois usages : le bouton de l'action principale (au plus un par vue ou groupe d'actions), le badge de promotion, le carré du logotype. Soulignements, icônes, pastilles, puces et flèches sont en `ink-foreground` sur la scène et en `foreground` sur la vitrine.

**La règle du citron porteur.** Un aplat citron porte toujours un texte ou une icône en encre (`accent-foreground`). Jamais de texte, de trait ou d'icône citron, ni sur clair (contraste insuffisant) ni sur sombre (le citron cesserait d'être rare).

**La règle du survol neutre.** Les survols et éléments surlignés des composants shadcn (menus, listes, select, command, calendrier) utilisent `muted`, pas `accent`. Le défaut shadcn `focus:bg-accent` / `hover:bg-accent` peindrait chaque ligne de menu en jaune : tout composant ajouté doit être remappé sur `muted` / `foreground`.

## Typography

**Display Font:** Urbanist Variable (avec ui-sans-serif, system-ui, sans-serif)
**Body Font:** Urbanist Variable (même famille)

**Character :** une géométrique humaniste unique, serrée et semi-grasse en titre pour la présence d'une page de lancement, aérée en texte pour la lecture sur téléphone. Le jeu stylistique `ss01` est activé sur tout le `body` ; les prix et compteurs utilisent les chiffres tabulaires.

### Hierarchy
- **Display** (600, clamp(2.75rem, 6.2vw, 5.25rem), interlignage 0.98, −0.035em) : titre du hero uniquement, composé sur deux à trois lignes (espaces insécables pour tenir les groupes de mots).
- **Headline** (600, clamp(2.25rem, 4.5vw, 3.5rem), 1 à 1.02, −0.03em) : titres de section (« Le catalogue », section assistant).
- **Headline-sm** (600, clamp(2rem, 4vw, 3rem), 1.05, −0.03em) : titre de conversion en bas de page ; variante 1.875 à 2.25rem (−0.025em) pour les titres de bloc courts (« Payez comme vous voulez. »).
- **Title** (600, 1.5rem mobile → 1.875rem, −0.02em) : titres de rayon (High-tech, Électroménager, Maison & déco).
- **Title-sm** (600, 1 à 1.125rem, interlignage serré) : nom de produit dans la tuile, titres de capacités de l'assistant.
- **Body-lg** (400, 1.125rem, 1.625) : chapôs sous les titres, en `muted-foreground` ou `ink-muted`, largeur max ~34-36rem.
- **Body** (400, 1rem ; 0.93rem dans les bulles de conversation) : texte courant, descriptions de capacités.
- **Price** (600, 1.125rem, chiffres tabulaires) : prix en Ariary, milliers séparés à la française via `formatPrice` (`55 000 Ar`) ; ancien prix en 0.875rem barré `muted-foreground`.
- **Label** (500, 0.875rem ; 0.95rem pour les liens de navbar et les boutons `xl` en 600) : boutons, liens, puces de rayon et de thèmes.
- **Caption** (500, 0.75rem) : badges, puces de la conversation, mentions légales, sous-titre de l'assistant.

### Named Rules
**La règle du titre serré.** Tout titre de 1.5rem et plus porte un interlettrage négatif (−0.02em à −0.035em, plus serré à mesure qu'il grossit) et `text-wrap: balance`. Jamais de titre en capitales espacées.

**La règle du prix lisible.** Un prix est toujours en 600, chiffres tabulaires, formaté par `formatPrice`, et c'est l'élément le plus contrasté de sa tuile après le nom.

## Layout

- **Conteneur :** largeur max 80rem (`max-w-7xl`) centrée ; gouttières 16px mobile, 24px dès 640px, 32px dès 1024px. Aucune page ne défile horizontalement.
- **Grille :** 12 colonnes dès 1024px, gouttière 32-40px. Hero en 6/6 (texte / composition produit), section assistant en 6/6 centrée verticalement, bloc paiement en 4/8. Sous 1024px, tout s'empile : texte d'abord, image ensuite.
- **Rythme vertical :** sections à 96px de padding vertical (128px dès 1024px), le catalogue à 80/112px en haut ; 48px entre blocs d'une même section ; 16-24px entre un titre et son chapô ; 80px entre deux rayons.
- **Catalogue :** tuiles blanches sur gris vitrine ; 2 colonnes sur mobile, 4 dès 1024px ; 16px (24px dès 640px) entre colonnes, 40px entre rangées. Une barre de rayons collante (`top: 64px`, sous la navbar, fond `background`, filet inférieur) offre les raccourcis ; elle défile horizontalement sur mobile sans barre visible.
- **Navbar :** fixe, 64px, transparente sur le hero, encre pleine dès 12px de défilement. Les ancres ont un `scroll-margin-top` de 5rem.
- **Hero :** hauteur `min(100svh, 58rem)`, contenu commençant à 112px du haut sur mobile (96px desktop) pour dégager la navbar.
- **Points de rupture :** 640px (gouttières), 768px (navbar complète, menu burger en dessous), 1024px (grilles 12 colonnes, faisceau déplacé à droite).

## Elevation & Depth

Le système est **plat sur la vitrine, éclairé sur la scène**. Sur fond clair, aucune ombre : la séparation vient des valeurs (tuile `surface` blanche sur `background` gris) et des filets `border`. Sur la scène, la profondeur est une affaire de lumière : un dégradé radial (`hero-stage`) puis un cœur de faisceau blanc (`hero-spot`) derrière la composition produit, et un grain de bruit à 6 % en `screen` (`hero-grain`). Les rares ombres sont des ombres portées longues et diffuses, toujours noires, toujours sur encre.

### Shadow Vocabulary
- **Panneau flottant** (`box-shadow: 0 30px 80px -30px oklch(0 0 0 / 0.7)`) : panneau de conversation sur la scène.
- **Navbar défilée** (`box-shadow: 0 1px 0 var(--ink-border), 0 8px 24px -12px oklch(0 0 0 / 0.5)`) : navbar une fois la page défilée.

### La photo dans la lumière (technique multiply)
Les photos produit sont des JPEG détourés sur fond blanc pur. Posées en `mix-blend-mode: multiply` sur une zone claire, leur fond disparaît et le produit semble éclairé par la scène ou posé dans la tuile, sans détourage.
- **Hero :** fond opaque `hero-stage` (encre + halo radial), puis le disque `hero-spot` (blanc pur au centre, dégradé vers le transparent) ; les photos (lampe LED, casque, bouilloire) sont placées en absolu dans le cœur blanc du disque, en versions au blanc strict (`/images/hero/`, niveaux + seuil ≥ 246 → 255). Pas d'étiquette prix dans le hero.
- **Catalogue :** la photo (contenue, marge interne de 12 %) se fond dans la tuile blanche `surface`.
- **Contraintes :**
  - Toute photo destinée au `multiply` doit avoir un fond blanc pur (niveaux ajustés au besoin) : un fond cassé ou gris laisse un rectangle visible.
  - Le fond derrière la photo doit être clair et opaque. Sur l'encre, `multiply` rend la photo noire.
  - Les produits blancs ou très clairs disparaissent avec leur fond et ne gardent que leurs ombres propres. Dans le faisceau du hero, ne placer que des produits sombres, métalliques ou saturés (casque, lampe noire, bouilloire inox) ; dans les tuiles, un produit blanc reste lisible par ses ombres, ce qui est accepté.
  - Aucune `transform`, `filter`, `opacity < 1`, `will-change` ni `isolation` sur le conteneur de la composition ou entre les photos et la lumière : cela isole le groupe et casse le fondu. Pour animer, animer les photos elles-mêmes ou un élément frère.
  - Chaque photo garde un `alt` (nom du produit).

### Named Rules
**La règle de la vitrine plate.** Aucune ombre sur fond clair : ni tuile, ni carte, ni bouton. Si un élément clair semble avoir besoin d'une ombre, il lui faut un changement de valeur de fond (blanc sur gris vitrine).

**La règle de la lumière qui détoure.** Les produits ne sont jamais encadrés par une carte ombrée : c'est la lumière (faisceau ou tuile blanche) qui les découpe, par `multiply`, à partir d'un fond blanc pur.

## Shapes

Rayon de base 8px (`--radius: 0.5rem`), décliné par multiplicateurs : 4.8px (`sm`), 6.4px (`md`), 8px (`lg`), 11.2px (`xl`), 14.4px (`2xl`).
- **Rectangles doux (8px) :** tous les boutons. Pas de bouton pilule.
- **Tuiles (11.2px) :** médias produit, carrés (`aspect-square`), découpe `overflow: hidden`.
- **Panneaux (14.4px) :** panneau de conversation et bulles (coin d'origine réduit à 6.4px : bas-droit pour le client, bas-gauche pour l'assistant).
- **Pilules :** réservées aux éléments d'étiquetage, de filtrage et de raccourci : badges, puces de rayon, puces de thèmes du hero, puces de la conversation, avatar de l'assistant.
- **Carré du logotype :** carré citron à coins 4/20 barré de deux traits encre, repris en petites puces carrées encre (coins 3px) dans la liste des paiements.

## Components

### Buttons
Rectangles francs, fermes, à texte semi-gras ; la couleur dit le contexte (scène ou vitrine) et l'importance (citron = action principale).
- **Shape :** rayon 8px ; taille `xl` (48px de haut, 24px de padding horizontal, 0.95rem 600, icône 1.1rem) pour toute action de page ; 40px dans la navbar ; tailles par défaut (32px) dans les interfaces denses.
- **Accent (`accent`) :** citron, texte encre ; survol `accent-strong`. L'action principale de la vue : créer un compte, ouvrir l'assistant, accéder à son espace, acheter. Un seul par groupe d'actions.
- **Primary (`default`) :** encre sur vitrine, texte clair ; survol à 80 % d'opacité. Action principale non commerciale sur fond clair.
- **Inverse (`inverse`) :** lumière sur la scène, texte encre ; survol à 85 %. Action de navigation principale sur l'encre (« Voir le catalogue »).
- **Contour de scène (`ink-outline`) :** filet `ink-border`, fond blanc à 5 %, texte lumière ; survol à 12 %. Action secondaire sur l'encre.
- **Outline / Ghost / Secondary :** actions secondaires sur la vitrine ; survol `muted` (jamais `accent`).
- **Focus / Active :** anneau `ring` à 50 % de 3px + bordure `ring` ; enfoncement de 1px à l'appui ; désactivé à 50 % d'opacité.
- **Composition :** sur mobile, les boutons d'un groupe s'empilent en pleine largeur ; dès 640px ils passent en ligne. Un lien texte discret peut suivre un bouton `accent` (« Pas encore de compte ? Créez-le »).

### Badges
- **Style :** pilule de 20px, 0.75rem 500, posée en haut à gauche du média produit (12px de marge).
- **Accent :** remise uniquement (`−21 %`). **Default (encre) :** « Populaire ». **Outline sur `surface` :** « Nouveau ». Un seul badge par produit, la remise prime.

### Tuile produit
- **Média :** carré blanc `surface` sur le gris vitrine, rayon 11.2px, photo à fond blanc pur contenue avec 12 % de marge, fondue en `multiply` ; au survol, la photo grandit à 104 % en 500ms `ease-out-expo`.
- **Texte (sous le média, pas dans une carte) :** nom (title-sm), description en deux lignes max (`muted-foreground`), prix (price) et ancien prix barré, puis ligne de stock avec pastille 6px : `success` « En stock », `foreground` « Plus que N en stock » (sous 10 unités, texte en `foreground`).
- **Pas de bordure, pas d'ombre, pas de fond de carte autour du texte.**

### Puces
- **Rayons (vitrine) :** pilules de 36px, fond `surface`, filet `border`, label 0.875rem 500, compteur en `muted-foreground` tabulaire ; au survol, le filet fonce (`foreground` à 30 %).
- **Thèmes de l'assistant (scène, hero) :** liens vers `/client` en pilules de 36px, filet `ink-border`, texte `ink-foreground` 0.875rem 500 ; au survol, filet à 40 % de lumière et fond à 8 %. Précédées d'une ligne d'introduction en `ink-muted` qui les nomme.

### Navigation
- **Style :** navbar fixe de 64px, logotype à gauche, liens en 0.95rem 500 `ink-muted`, lumière au survol ; le lien « Assistant IA » porte l'icône bulles de conversation.
- **Actif :** texte lumière + soulignement `ink-foreground` de 2px qui se déploie (`scale-x`, 300ms `ease-out-expo`), suivi par la section à l'écran.
- **Actions :** « Se connecter » en lien texte (`ink-muted`, `ink-foreground` au survol), « Créer un compte » en bouton `accent` de 40px.
- **Mobile (< 768px) :** bouton burger 40px ; le menu couvre tout l'écran (`fixed inset-0`, `role="dialog"`) : voile `ink` à 70 % + `backdrop-blur-xl` (seul flou du système, demandé pour ce menu), liens en display 2.25rem, boutons `accent` et `ink-outline` en taille `xl` pleine largeur en bas. Fondu 300ms puis entrée décalée des liens (50ms). Page figée pendant l'ouverture, fermeture par Échap, par un lien ou au passage en desktop.
- **Pied de page :** encre, logotype + phrase, liens en deux colonnes 0.875rem `ink-muted`, ligne légale en 0.75rem sous un filet `ink-border`.

### Panneau de conversation (signature)
- **Contenant :** `ink-raised`, filet `ink-border`, rayon 14.4px, ombre « Panneau flottant » ; en-tête avec avatar rond en lumière portant l'icône bulles en encre, nom, sous-titre « Réponses préparées, en français » en `ink-muted`, et pilule « Exemple » (une conversation d'exemple est toujours étiquetée comme telle).
- **Bulles :** client en lumière/encre alignées à droite, assistant en blanc à 9 % sur encre alignées à gauche ; max 85 % de largeur ; puces de thèmes en pilules contour sous le message d'accueil.
- **Escalade :** ligne centrée en `ink-foreground`, 0.75rem 500, avec icône casque : c'est la seule ligne d'événement de l'exemple. Le vrai chat (espace client, ci-dessous) en a quatre.
- **Défilement :** hauteur fixe (28rem, 32rem dès 640px) ; la liste défile (`overflow-y: auto`, `overscroll-behavior: contain`, barre fine), reste ancrée en bas à chaque nouveau message, et s'efface en haut par un masque (`mask-image: linear-gradient(to bottom, transparent, black 2.5rem)`).
- **Rejeu :** 4 lignes visibles d'emblée, la suite se rejoue quand 40 % du panneau est visible ; indicateur de saisie (trois points pulsés décalés de 160ms) avant chaque réponse ; à la fin, 3,5 s de pause, fondu de la liste (400ms) puis reprise du début, en boucle infinie (aucun bouton).

### Espace client : conversation plein écran (`/client`)
La conversation est l'écran entier, posée sur la scène encre comme une messagerie. Ce n'est pas un widget dans un tableau de bord.
- **Cadre :** `bg-ink` du haut en bas (`h-svh`) ; seule la liste défile, le compositeur reste en bas. Pas de barre du haut.
  - Un faisceau très doux (radial, lumière à 12 %) tombe du haut sur la colonne.
  - L'espace porte la classe `dark` : les composants shadcn y prennent les jetons sombres, avec l'anneau de focus en lumière (`--sidebar-ring: ink-foreground`).
- **Menu (shadcn) :** sur desktop (≥ 768px), une sidebar fixe de 16rem (`Sidebar collapsible="none"`, fond `sidebar` sombre, filet à droite). Sur mobile, le même menu dans un `Drawer` qui glisse depuis la droite, ouvert par un bouton menu placé à droite du bandeau. Contenu, de haut en bas :
  - logotype ;
  - « Nouvelle conversation » :
    - si l'assistant répond, une confirmation (AlertDialog) termine la conversation en cours puis en ouvre une ;
    - avec un conseiller, ou dans une conversation tout juste ouverte, l'entrée est désactivée avec une ligne d'explication ;
  - « Mes commandes » : une ligne à filet par commande (numéro, statut, date et montant) avec un bouton `ink-outline` « Suivre » qui pose la question à l'assistant ; encadré en pointillés si aucune commande. Quand un conseiller est attendu ou présent, les boutons « Suivre » sont désactivés et une ligne en caption explique « Un conseiller s'occupe de vous : donnez-lui directement le numéro de commande. » ;
  - « Historique » : toutes les conversations, la conversation en cours comprise (pastille `success`), titrées par la première question écrite, avec état et date ; celle à l'écran est surlignée. Une ancienne s'ouvre en lecture seule (`/client/conversations/:id`) : bandeau « Ancienne conversation » avec retour, pas de compositeur ni de réponses rapides, et une ligne « Lecture seule » avec « Revenir à l'assistant » ;
  - tout en bas : le menu du compte (avatar à initiales, nom et rôle). Un clic ouvre vers le haut un `Popover` de la largeur de l'entrée : « Profil » (désactivé, « Bientôt »), « Accueil » (page publique) et « Déconnexion ».
- **Terminer :** tant que seul l'assistant répond, un bouton `ink-outline` « Terminer » (icône seule sous 640px) se place dans le bandeau. Après confirmation, la conversation passe à « Conversation terminée », puis le panneau de notation apparaît. Il disparaît dès qu'un conseiller est en jeu : c'est lui qui clôture.
- **Bandeau « qui répond » :** pleine largeur, sous la navbar : avatar rond de 40px, nom en 600, sous-titre `ink-muted`, pilule « En direct » / « Reconnexion… » à droite. Sous 640px, la pilule disparaît : un point de 12px cerclé d'encre, en bas à droite de l'avatar, la remplace (le libellé reste lu par les lecteurs d'écran). Quatre personnes :
  - assistant : avatar lumière, icône bulles ;
  - file d'attente : contour, icône casque ;
  - conseiller nommé : avatar lumière, initiales ;
  - fin : contour, coche.

  Le changement de personne se fait en fondu de 300ms, seulement au passage de main, jamais au chargement.
- **Fil :** colonne de 44rem ancrée en bas, effacée en haut par un masque de 1.5rem. La liste défile sans barre visible (`scrollbar-width: none`), côté client comme côté agent.
  - Bulles du panneau signature. Le nom du conseiller (ou « Assistant » après la reprise) est posé au-dessus du premier message d'une suite.
  - L'heure en 0.7rem `ink-muted` tabulaire, à la fin de chaque suite.
  - Les nouveaux messages entrent en fondu et montée de 0.5rem, en 500ms ; ce qui est déjà là au chargement ne s'anime pas.
- **Lignes d'événement :** trois lignes centrées en caption avec icône (casque pour « a rejoint la conversation » et « transmise à un conseiller », coche pour « conversation terminée »). Les messages système, comme l'assistant indisponible, sont un encadré à gauche avec un filet `ink-border` et une icône info, en 0.875rem.
- **Réponses rapides :** pilules contour de 36px sous le dernier message du bot. « Parler à un conseiller » s'ajoute après une incompréhension ou un message système.
- **Compositeur :** champ `ink-raised` à filet `ink-border` ; bouton `inverse` « Envoyer ». À vide, le bouton est en contour `ink-border`, jamais en gris plein.
- **Fin de conversation :** le compositeur est remplacé par la notation de 1 à 5, sur des rectangles de 44px, la note choisie en lumière. Le bouton citron « Envoyer mon avis » est la seule action principale, avec un lien « Passer » à côté. Une fois la conversation fermée, le citron passe à « Nouvelle conversation ».
- **Focus sur l'encre :** anneau en `ink-foreground` (`.bg-ink :focus-visible`), car l'anneau `ring` gris y manque de contraste.

### Espace agent : file et conversations (`/agent`)
Même scène que le client, vue de l'autre côté du comptoir : pas de tableau de bord en cartes ni de tableau de tickets.
- **Sidebar (18rem, shadcn, sombre) :** logotype et « Service client ».
  - Interrupteur `Switch` « Disponible / Indisponible » dans un cadre `sidebar-border`, avec une ligne qui dit ce que ça change (RM2).
  - File d'attente : lignes denses avec le nom du client, le motif (« Réclamation », « Demande un conseiller », « Assistant sans réponse ») et l'attente écoulée en badge tabulaire, mise à jour toutes les 30 s.
  - « Mes conversations » : une pastille lumière et l'heure de la dernière activité.
  - « Terminées » : en atténué.
  - En bas, le même menu du compte que l'espace client (popover « Profil », « Accueil », « Déconnexion »).
  - Sur mobile, le même menu passe dans un drawer droit.
- **Fil en miroir :** même `ChatWindow`, avec `viewer="agent"`.
  - Les messages du conseiller sont à droite, en lumière ; le client et l'assistant sont à gauche, nommés au début de chaque suite.
  - Pas de réponses rapides.
  - Les trois points signalent que le client écrit.
- **Bas de page :**
  - Compositeur quand la conversation est affectée au conseiller.
  - Sinon, une ligne d'état (motif et attente, autre conseiller, terminée).
  - Le bouton citron « Prendre en charge » est le seul citron de l'espace.
- **Clôturer :** un bouton `ink-outline` dans le bandeau (icône seule sur mobile), avec confirmation.
- **Affectation automatique :** quand une escalade est affectée au conseiller (RM2), un toast « Une conversation vous a été affectée » propose « Ouvrir ».

### Espace administrateur : supervision (`/admin`)
Même scène que les espaces client et agent, avec la même sidebar.
- **Menu :** sidebar fixe de 16rem (logotype et « Administration », liens « Tableau de bord », « Journal » et « Utilisateurs », menu du compte en bas). Sur mobile, un bandeau « Administration » ouvre le même menu dans un drawer droit.
- **Contenu :** défile seul ; le journal tient dans une colonne de 56rem, le tableau de bord et les comptes prennent toute la largeur. Listes en `ink-raised` à filet `ink-border`, sans ombre ; survol à 8 % de lumière.
- **Tableau de bord (`/admin`) :** pleine largeur, grille de 12 colonnes dès 1280px, panneaux `ink-raised` à filet `ink-border` (rayon 14.4px). De haut en bas : « En ce moment » (en grand, les clients en file sans conseiller affecté ; dessous : file, affectés sans réponse, en échange, avec l'assistant, conseillers disponibles, attente moyenne) à côté de l'activité (trois courbes, période 7 ou 30 jours) ; clients, agents, administrateurs, commandes ; équipe, résolution par l'assistant et satisfaction ; intentions, motifs d'escalade, états.
- **Graphiques (Recharts) :** une série par graphique, teinte unique `chart-line` (bleu doux, hue 260, réservé aux graphiques), effectifs écrits, infobulle au survol. Jamais le citron d'action.
- **Camembert (motifs d'escalade) :** seul graphique multicolore. Bleu `chart-cat-1` (demande un conseiller), or `chart-cat-2` (réclamation), vert `chart-cat-3` (assistant sans réponse), parts séparées par 2px, légende toujours visible avec effectif et pourcentage.
- **Utilisateurs (pleine largeur) :** « Data Table » shadcn (nom, email, rôle, date de création, disponibilité, compte, action sur le compte), 10 comptes par page ; au-dessus, recherche par email (différée de 300 ms), filtre par rôle et heure de la dernière actualisation (toutes les 15 s). Bouton `inverse` « Nouveau compte » qui ouvre un `Dialog` shadcn (pastille d'icône, titre centré, formulaire, pied « Annuler » / « Créer le compte ») ; la désactivation se confirme. Deux actions distinctes et nommées en entier : « Rendre disponible / indisponible » (conseillers, bouton `ink-outline` dans la colonne disponibilité) et « Désactiver / Réactiver le compte » (colonne d'action, `destructive` / `inverse`) ; quand la désactivation est interdite, le bouton est grisé et la raison écrite dessous.
- **Filtres :** `DropdownMenu` shadcn (bouton `ink-outline`, choix coché), jamais le `select` natif.
- **Clôture depuis le journal :** dans le détail d'une conversation avec l'assistant ou un conseiller, un bouton `ink-outline` « Clôturer » à droite du titre ouvre la même confirmation (`AlertDialog`) que côté client ; toast de succès ou d'erreur.

### Mouvement
- **Courbe unique :** `ease-out-expo` (cubic-bezier(0.16, 1, 0.3, 1)).
- **Entrées :** fondu + montée de 0.5rem, 500ms. **Survols :** 300ms (soulignement, flèches des boutons) à 500ms (zoom photo). **Navbar :** transition de fond 300ms.
- **Mouvement réduit :** toutes les durées tombent à 0.01ms, le défilement doux est coupé, la conversation s'affiche entière, sans boucle.

## Do's and Don'ts

### Do:
- **Do** alterner scène encre (`ink`) et vitrine claire (`background`, tuiles `surface`) d'une section à l'autre, et choisir les variantes de bouton selon le fond : `inverse` / `ink-outline` / `accent` sur l'encre, `default` / `outline` / `accent` sur la vitrine.
- **Do** réserver le citron à l'aplat du bouton d'action principale (un par vue ou groupe d'actions), aux badges de promotion et au carré du logotype.
- **Do** mettre tous les autres signaux (soulignement actif, icônes, pastilles, puces, flèches) en `ink-foreground` sur la scène et en `foreground` sur la vitrine.
- **Do** représenter l'assistant par des bulles de conversation (`MessagesSquareIcon`), un casque pour le conseiller, et toujours étiqueter un exemple de conversation comme tel.
- **Do** préparer chaque photo destinée au `multiply` sur un fond blanc pur, la poser sur un fond clair opaque, et ne placer que des produits sombres ou colorés dans le faisceau du hero.
- **Do** utiliser `muted` pour tout survol ou élément surligné de menu, liste, select ou command (remapper le `bg-accent` par défaut de shadcn).
- **Do** écrire les prix en Ariary en 600 tabulaire via `formatPrice` (`55 000 Ar`), avec l'ancien prix barré en `muted-foreground` et un texte `sr-only` « au lieu de ».
- **Do** animer en fondu + montée courte avec `ease-out-expo`, et vérifier que tout reste lisible et complet sous `prefers-reduced-motion`.
- **Do** garder les titres serrés (−0.02em à −0.035em) et équilibrés (`text-wrap: balance`).

### Don't:
- **Don't** utiliser le citron en texte, trait, icône, pastille ou soulignement, ni comme aplat décoratif, fond de section ou couleur de survol générique.
- **Don't** mettre plus d'un bouton `accent` dans un même groupe d'actions.
- **Don't** illustrer l'assistant avec l'iconographie de l'IA générative (étincelles, baguette magique, cerveau, dégradés « IA ») : c'est un assistant à réponses préparées.
- **Don't** appliquer `transform`, `filter`, `opacity` ou `will-change` au conteneur de la composition produit du hero : le fondu `multiply` cesse de fonctionner.
- **Don't** fondre en `multiply` une photo sur l'encre ou une photo à fond cassé, ni placer un produit blanc dans le faisceau : il disparaît.
- **Don't** mettre d'ombre sur la vitrine claire, ni enfermer les produits dans des cartes ombrées.
- **Don't** arrondir les boutons en pilule : les pilules sont réservées aux badges, puces et étiquettes.
- **Don't** introduire une seconde famille de caractères ni une seconde couleur vive.
