# TP5 — Sécurisation d’une application Spring et Angular avec Keycloak

**Réalisé par : Majda Ait Lamouden**  
**Filière : II-BDCC 3**  
**Module : Systèmes Distribués et DevOps**

## Objectifs

Ce travail met en place une authentification centralisée avec Keycloak 19, puis l’applique à une application de commerce composée d’un catalogue, d’un service de commandes et d’un client Angular. Il couvre la création d’un realm, les utilisateurs et leurs rôles, les différents échanges de jetons, ainsi que le contrôle des accès dans le navigateur et dans les API.

Les services sont des serveurs de ressources OAuth2. Ils vérifient les JWT émis par Keycloak avant de traiter les demandes. Le détail d’une commande nécessite également un appel au catalogue : le jeton de l’utilisateur accompagne cet appel OpenFeign afin de conserver son identité entre les deux services.

## Architecture et environnement

```mermaid
flowchart LR
    U[Utilisateur] --> A[Angular :4200]
    A <-->|OpenID Connect · code + PKCE| K[Keycloak 19 :9080]
    A -->|Bearer JWT| O[Order Service :8588]
    A -->|Bearer JWT| I[Inventory Service :8587]
    O -->|OpenFeign · relais du JWT| I
    O --> D1[(H2 commandes)]
    I --> D2[(H2 produits)]
    K --> D3[(Volume Keycloak)]
    K -.->|Clés publiques JWKS| O
    K -.->|Clés publiques JWKS| I
```

| Composant | Version / rôle | Adresse locale |
|---|---|---|
| Keycloak | 19.0.3, fournisseur d’identité | <http://localhost:9080> |
| Inventory Service | Spring Boot 3.3.5, Java 17 | <http://localhost:8587> |
| Order Service | Spring Boot 3.3.5, OpenFeign, Spring Cloud 2023.0.3 | <http://localhost:8588> |
| Client web | Angular 20.3.0, keycloak-js 19.0.3 | <http://localhost:4200> |
| Documentation du catalogue | Swagger UI, OAuth2 | <http://localhost:8587/swagger-ui/index.html> |
| Documentation des commandes | Swagger UI, OAuth2 | <http://localhost:8588/swagger-ui/index.html> |

Le projet Maven regroupe `security-common`, `inventory-service` et `order-service`. Le premier module centralise la validation des jetons, la conversion des rôles et la configuration OpenAPI. Chaque service conserve ses propres données et sa propre audience OAuth2.

## Configuration de Keycloak

Le realm `bdcc-realm` contient deux utilisateurs : `reader`, titulaire du rôle `USER`, et `majda`, titulaire de `USER` et `ADMIN`. Le compte `admin` du realm `master` sert uniquement à administrer Keycloak.

| Client | Configuration | Usage |
|---|---|---|
| `angular-app` | Public, Authorization Code avec PKCE S256 | Connexion Angular et Swagger UI |
| `ecom-service` | Confidentiel, compte de service | Échange `client_credentials` |
| `inventory-service` | Bearer-only | Audience du catalogue |
| `order-service` | Bearer-only | Audience des commandes |
| `other-app` | Public, sans les audiences des API | Vérification du rejet d’un jeton destiné à un autre client |

Les audiences `inventory-service` et `order-service` sont ajoutées aux jetons des clients autorisés. Les URI de redirection et les origines web correspondent aux adresses locales de l’application et des deux Swagger UI. Le compte de service reçoit les rôles nécessaires à la consultation des commandes et du catalogue.

![Clients du realm bdcc-realm](screenshots/01-keycloak-clients.png)

*Figure 1 — Clients publics, confidentiels et serveurs de ressources déclarés dans le realm.*

![Rôles USER et ADMIN](screenshots/02-keycloak-roles.png)

*Figure 2 — Rôles applicatifs utilisés pour les autorisations.*

### Échanges de jetons et durées de validité

La première partie vérifie le flux `password` avec le compte lecteur. Ce flux reste activé pour l’exercice ; le navigateur utilise le flux Authorization Code avec PKCE et présente les identifiants directement à Keycloak.

Le jeton d’accès observé utilise **RS256**. Ses attributs comprennent l’émetteur `http://localhost:9080/realms/bdcc-realm`, le nom `reader`, le rôle `USER` et les deux audiences attendues. Le jeton de renouvellement observé porte le type `Refresh` et utilise **HS256**. Les API acceptent le jeton d’accès et valident sa signature avec les clés publiques du realm ; elles ne reçoivent pas le jeton de renouvellement.

Le renouvellement fournit un nouveau couple de jetons. La rotation est activée avec une réutilisation maximale égale à zéro : une seconde tentative avec l’ancien refresh token est rejetée. Le flux `client_credentials` est également exécuté avec le client confidentiel ; un secret incorrect entraîne un refus.

| Réglage vérifié | Configuration initiale | Valeur temporaire testée | Valeur restaurée |
|---|---:|---:|---:|
| Durée du jeton d’accès | 300 s | 120 s | 300 s |
| Délai d’inactivité SSO, reflété dans le refresh token émis | 1 800 s | 900 s | 1 800 s |

Ces valeurs ont été contrôlées sur la différence `exp - iat` des jetons nouvellement émis. Le renouvellement dépend également de la session Keycloak, dont la durée maximale est fixée à dix heures. Les résultats ne reposent donc pas uniquement sur les valeurs affichées dans la console.

![Durée des jetons et rotation](screenshots/03-keycloak-tokens.png)

*Figure 3 — Jeton d’accès de cinq minutes et rotation du refresh token sans réutilisation.*

Le fichier [jwt-analysis.json](verification/jwt-analysis.json) conserve seulement les en-têtes et les attributs utiles à l’analyse. Aucun jeton brut, mot de passe ou secret client n’est publié.

## Protection des microservices

Spring Security fonctionne sans session HTTP. Pour chaque JWT, il vérifie la signature, les dates de validité, l’émetteur et l’audience propre au service. Les rôles contenus dans `realm_access.roles` deviennent des autorités `ROLE_USER` et `ROLE_ADMIN`, exploitées par `@PreAuthorize`.

| Opération | Autorisation |
|---|---|
| Consulter les produits | `USER` ou `ADMIN` |
| Créer, modifier ou supprimer un produit | `ADMIN` |
| Consulter les commandes et leurs détails | `USER` |
| Lire `/api/me` | Utilisateur authentifié |
| Documentation OpenAPI et état de santé | Accès public |

Une requête sans jeton reçoit **401**. Une écriture effectuée par `reader` reçoit **403**. Les essais vérifient aussi qu’une modification frauduleuse du rôle dans le contenu du JWT invalide la signature, et qu’un jeton signé correctement mais dépourvu de l’audience attendue reçoit **401**.

Le service de commandes stocke les commandes et leurs lignes dans une base H2 distincte. L’entité utilise la table `orders`, ce qui évite le mot réservé SQL `order`. Les lignes conservent le prix au moment de la commande. L’appel au catalogue enrichit la réponse avec le nom et les informations du produit, sans recalculer le montant historique à partir d’un prix éventuellement modifié.

Un intercepteur OpenFeign récupère le JWT de l’authentification Spring et transmet l’en-tête `Authorization: Bearer …` au catalogue. Le contrôle d’accès s’effectue donc également sur cet appel interne. La première commande associe un ordinateur à 8 900 MAD et deux écrans à 2 450 MAD, soit **13 800 MAD**. Sa réponse complète est conservée dans [order-response.json](verification/order-response.json).

## Authentification et autorisations Angular

Le client initialise Keycloak, utilise PKCE S256 et renouvelle le jeton avant son expiration. Un intercepteur HTTP ajoute le Bearer uniquement aux deux origines des API. La configuration CORS des services autorise l’origine `http://localhost:4200` et les en-têtes nécessaires.

Les routes de commandes nécessitent `USER`. La page de gestion des produits nécessite `ADMIN`. Cette règle de navigation réserve l’interface de gestion à l’administrateur ; la lecture de l’API catalogue reste permise à `USER`, notamment pour enrichir les commandes. Les contrôles côté serveur protègent les opérations même lorsqu’un utilisateur appelle directement les endpoints.

![Commandes accessibles au lecteur](screenshots/04-reader-orders.png)

*Figure 4 — Le compte lecteur consulte les commandes après authentification.*

![Refus de la route produits pour le lecteur](screenshots/05-reader-denied.png)

*Figure 5 — Une navigation directe vers la gestion du catalogue est refusée au lecteur.*

![Catalogue administrateur](screenshots/06-admin-products.png)

*Figure 6 — Le compte Majda possède les deux rôles et peut accéder au formulaire de création.*

![Détail de commande enrichi](screenshots/07-order-details.png)

*Figure 7 — Les informations du catalogue sont obtenues par l’appel OpenFeign authentifié.*

Swagger UI utilise le même client public avec OAuth2 et PKCE. Après autorisation, l’exécution de la lecture d’une commande renvoie les produits enrichis. La capture présente la réponse, sans exposer l’en-tête d’authentification.

![Réponse Swagger après autorisation OAuth2](screenshots/08-swagger-authorized.png)

*Figure 8 — Résultat HTTP de la consultation d’une commande protégée dans Swagger UI.*

## Exécution et reproduction

Prérequis : Java 17, Maven 3.9, Node.js 20.19 ou version compatible supérieure, npm, Python 3, Docker et Docker Compose. Les ports 4200, 8587, 8588 et 9080 doivent être disponibles.

Depuis la racine du dépôt :

```bash
mvn clean verify
cd frontend
npm ci
npm run build
cd ..
./start.sh
python3 verification/check.py
```

Le démarrage génère les identifiants locaux dans `.env`, prépare l’import du realm, démarre Keycloak, affecte les rôles au compte de service, puis lance les deux services et Angular. Il attend la disponibilité des services avant de poursuivre.

| Identifiant local | Utilisateur / client | Clé privée dans `.env` |
|---|---|---|
| Console Keycloak | `admin` | `KEYCLOAK_ADMIN_PASSWORD` |
| Administrateur applicatif | `majda` | `ADMIN_USER_PASSWORD` |
| Lecteur | `reader` | `READER_PASSWORD` |
| Client confidentiel | `ecom-service` | `SERVICE_CLIENT_SECRET` |

Les mots de passe et le secret sont générés au premier lancement. Le fichier `.env` et l’import contenant les identifiants, placé dans `.runtime`, sont exclus de Git. Le volume Docker conserve le realm : pour un redémarrage normal, il faut conserver le même `.env`. L’import initial ne remplace pas un realm déjà présent dans ce volume.

Pour arrêter les processus et le conteneur du TP :

```bash
./stop.sh
```

## Résultats des vérifications

La compilation Maven et la construction Angular ont réussi. Le scénario [verification/check.py](verification/check.py) a exécuté **31 contrôles d’intégration réussis** contre Keycloak et les deux services réellement démarrés. Le détail et la date réelle d’exécution figurent dans [results.json](verification/results.json).

Les contrôles couvrent la découverte OIDC, les trois échanges de jetons, la rotation, la modification puis la restauration des durées, les autorisations `USER` et `ADMIN`, le CRUD administrateur et la validation des données, le relais OpenFeign, les signatures et audiences invalides, les prérequêtes CORS et les descriptions OpenAPI. Les parcours lecteur et administrateur ont également été vérifiés dans Google Chrome, avec les captures intégrées ci-dessus.

Les données métier H2 sont recréées au démarrage des services. Keycloak est exécuté en mode développement pour cet environnement local. Cette réalisation illustre une chaîne d’authentification complète : connexion centralisée, contrôle des rôles dans l’interface, validation indépendante par chaque API et conservation de l’identité lors d’un appel entre services.
