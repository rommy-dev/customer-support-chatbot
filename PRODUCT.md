# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Clients** : particuliers à Madagascar (Antananarivo et province) qui achètent en ligne, souvent sur mobile, et ont des questions avant ou après un achat (livraison, paiement, suivi de commande, retours).
- **Agents** du service client : reprennent les conversations que l'assistant leur transmet.
- **Administrateur** : supervise les comptes et le journal des conversations.

Tsenako est une boutique fictive, construite dans le cadre du projet universitaire M1-EN « Chatbot d'assistance client événementiel », mais conçue comme si elle s'adressait à de vrais clients malgaches. Le jury est aussi un public de fait.

## Product Purpose

Une boutique en ligne (high-tech, électroménager, maison & déco, prix en Ariary) dont le service client passe d'abord par un assistant automatique. L'assistant répond aux questions fréquentes, donne le statut d'une commande et passe la main à un conseiller humain dès qu'il ne sait pas ou que le client le demande. Réussite : le client obtient sa réponse sans attendre, ou parle à un humain sans se répéter.

## Positioning

L'assistant est **à domaine fermé** (Rasa) : il classe chaque message dans une intention prévue et répond par un texte préparé, une entrée de la FAQ JSON ou une action codée. Ce n'est pas une IA générative. Sa promesse est la fiabilité et l'escalade propre vers un humain, pas la conversation libre.

## Operating Context

- Ouverture de session : l'assistant accueille et propose 6 thèmes en boutons : Livraison, Commande, Retour, Paiement, Compte, Horaires.
- Suivi de commande : numéro au format `CMD-12345`, statuts `en_preparation`, `expediee`, `livree`, `annulee`.
- Escalade : sur demande explicite, en cas de réclamation, ou après deux incompréhensions ; l'agent le moins chargé est affecté ; ensuite les messages vont directement à l'agent.
- Reprise de la conversation à la reconnexion ; abandon après 15 min d'inactivité tant que seul l'assistant répond (une demande transmise reste en file jusqu'à sa prise en charge) ; chaque échange est journalisé.
- Le chat client vit sur `/client` (connexion requise, rôle client).

## Capabilities and Constraints

- L'assistant sait : accueillir, répondre à la FAQ (livraison, retours, paiement, compte, horaires, avec synonymes comme « MVola » → paiement), donner le statut d'une commande, demander de reformuler, escalader, recadrer le hors-sujet, gérer les politesses.
- L'assistant ne sait pas : répondre hors FAQ, agir (commander, annuler, modifier, rembourser), personnaliser, comprendre autre chose que le français, traiter plusieurs demandes dans un même message.
- Les conseillers non plus n'agissent pas dans l'application : modifier ou annuler une commande, modifier ou fermer un compte, réinitialiser un mot de passe relèvent d'un back-office hors périmètre. Le conseiller recueille la demande et la transmet ; la FAQ le formule ainsi.
- Paiements acceptés (FAQ) : MVola, Orange Money, Airtel Money, carte bancaire, paiement à la livraison.
- Pas de panier ni de commande en ligne dans le périmètre actuel : le catalogue est une vitrine. Les commandes existantes viennent des données de démo ; le client les consulte dans « Mes commandes ». Dans la fiction, la boutique prend commandes et paiements par un canal hors application : la FAQ en parle sans jamais désigner un écran du site (pas de « validez la commande »).
- **Décision ouverte** : l'utilisateur a coché « infos produits / prix / stock » pour l'assistant, mais aucune intention ne le couvre aujourd'hui. Ne pas le promettre tant que ce n'est pas implémenté.

## Brand Commitments

- Nom : **Tsenako** (« mon marché » en malgache). Langue de l'interface : français.
- Référence visuelle imposée par l'utilisateur : la page produit Insta360 Luna Ultra (scène sombre, photo produit mise en lumière, sans géométrique, boutons blancs, CTA jaune).
- Navigation publique imposée : Tsenako, Accueil, Catalogue (ancre vers la liste des produits), Assistant IA (→ `/client`), Créer un compte, Se connecter.

## Evidence on Hand

- 12 produits réels avec photos sur fond blanc : `frontend/src/data/products.json`, images dans `frontend/public/images/<catégorie>/`.
- Exemple de conversation fourni par l'utilisateur (salutation, paiement MVola, suivi CMD-10234, escalade colis cassé) : peut être montré comme **exemple**.
- Absents, à ne pas inventer : avis clients, nombre de clients, délais de livraison chiffrés, zones de livraison, garanties, chiffres de performance de l'assistant.

## Product Principles

1. Dire vrai sur l'assistant : montrer ce qu'il fait, ne jamais lui prêter une intelligence générale.
2. L'humain reste à un message de distance : l'escalade est une fonctionnalité, pas un échec.
3. Mobile d'abord : la plupart des clients arrivent sur téléphone, parfois en connexion lente.
4. Prix en Ariary, lisibles d'un coup d'œil.

## Accessibility & Inclusion

WCAG 2.1 AA : contrastes, navigation clavier, `prefers-reduced-motion` respecté, textes alternatifs des photos produit.
