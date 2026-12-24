# Message Extraction Pipeline: first Store edition (draft)

**Policy decision update:** [First-edition policy decision and activation gates](RELEASE_POLICY_DECISION.md) (2026-12-24). Proposed local-first public scope and independent connector/recipient gates; no legal clearance or implementation. Preserve historical test evidence.

**Status (2026-12-23):** product and acceptance worksheet, not a reservation, approved listing, privacy policy publication, legal review, package build or submission. Source basis: [desktop distribution preview](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/6d3a7bbec274a7387b9f2326e51d3e0ddfb9680b/docs/DESKTOP_DISTRIBUTION.md) and its [desktop guide](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/6d3a7bbec274a7387b9f2326e51d3e0ddfb9680b/docs/DESKTOP.md). Reconcile against the actual integrated candidate before adopting any customer-facing claims. Use the existing [mandatory compliance worklist](RELEASE_REVIEW.md#first-edition-compliance-worklist-draft-no-clearance).

## Product decisions

Owner-confirmed product direction (2026-12-23): name, free MIT software/no publisher backend or keys, initial Windows 11 x64, proposed first version 1.0.0.0 if available, private Spain-first and manual publication. These are product choices, not actual Partner Center field values or release authorization. No final technical minimum OS or tester group has been confirmed.

| Decision | Proposal / status |
| --- | --- |
| Product name | **Message Extraction Pipeline** (owner-confirmed name; actual availability/reservation in Partner Center remains pending). No Store ID, package identity, publisher DN or final package version assigned. |
| Price and license | Owner requirement: free install and use, open-source MIT application, no paid features, subscription, publisher server or shared API credentials. Optional external services/hardware/accounts are obtained by the user; their terms and costs are not included. Individual bundled components retain their own licenses. |
| First release path | Owner-confirmed Spain-only private first, manual publication hold; propose future markets disabled to enforce the scope. Actual tester group and portal settings remain pending. Separate private Store-signed availability and installed acceptance from later public release. |
| Category and audience | Propose business productivity/order administration, not a general-purpose chatbot. Verify available category, exact product declarations, IARC and target audience in the real portal; never guess answers. |
| Platform | Owner-confirmed Windows 11 x64 first; proposed technical floor 10.0.26100.0 only if actual tests and supported serviced editions justify it. No Windows 10, ARM64 or older/unpatched floor promise. Confirm actual min/max tested versions. |
| Version / resources | Owner-confirmed proposed first version 1.0.0.0 if available and compatible with the real reservation. Confirm supported package resource languages; Spanish launcher observed in source, EN/ES listing text does not establish an English UI. |
| Capability | Standard-user Win32 MSIX (`win32App`, `mediumIL`, `runFullTrust` only). Justification: existing Tk launcher, local browser/panel, loopback service, chosen local files and per-user settings; optional external processes/accounts explicitly configured by the user. No startup task, Windows service, admin request, broad library/device capabilities or local microphone recording introduced by the package. Verify actual behavior and Store restricted-capability review. |
| Runtime and rights | No automatic servicing decision: actual Windows wheel closure and native import review select app-local reviewed or official VCLibs framework route; no silent DLL rename/removal or claim of redistribution clearance. |

## First usable scope

For the private acceptance candidate, exercise offline fictional demo, persistent demo/connected and local/cloud profile switches after restart, local signed ingestion, manual review, XLSX export and user-selected plain-text EML, absent external model/error/recovery, budgets and safe credential handling. Provision any local inference runtime/model separately; do not download one automatically or bundle weights. Use synthetic data/mock providers only unless separately authorized real-model acceptance is required.

Outlook manual import and WhatsApp Business receiver/speech are existing source **pilots**, not production integrations. Test only with separately authorized test assets and fictional messages; do not promote them as verified public features. Direct Gmail OAuth and Telegram are deferred. User-owned Meta inbound delivery requires a separately provisioned public HTTPS endpoint to the isolated webhook listener, not to the local control panel. Local demo and EML acquisition do not require a Google/Meta account. Optional external inference, speech and media retrieval can incur external provider costs, even when other parts of the pipeline run locally. No outbound messaging, account automation or accuracy promise.

Decide the first public scope after actual acceptance and provider/data-policy review. If optional pilot features remain reachable in the public build, their actual behavior and permissions must pass applicable gates; merely omitting a marketing claim is not a compliance measure. If the owner chooses a restricted first public scope, implement explicit, independently tested upstream gating rather than silently stripping code in the distribution recipe. Keep the original open-source capabilities and parallel inference development separate.

### Store personal-information gate

Review the actual chosen data flows against current [Microsoft Store Policies §10.5](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies#105-personal-information), particularly 10.5.2–10.5.5: opt-in and withdrawal for customer information shared externally, express written permission and withdrawal where the product publishes another person's information to a third party or gives a customer access to it, secure handling, and related-functionality plus express consent for highly sensitive information. This is a material gate for message-processing software, not an automatic determination that every use qualifies or fails. The software's operator consent does not establish authorization by individual message senders, and local-only does not by itself resolve storage/consent/security requirements. The intended first scope is ordinary authorized orders, not health/financial or other highly sensitive records. Review the treatment of incidental identifiers or sensitive content, actual local data protection and the ability to decline/withdraw, and the applicability of the noncustomer-sharing rule to each connector/provider. Do not send real third-party data to cloud inference/speech or advertise live integrations until the applicable Store and provider conditions are established and implemented. If needed, use a separately reviewed upstream consent/scope/security gate (not a silent Store-side behavior change); the private fictional demo remains a low-risk acceptance route. Obtain qualified legal review of the actual roles and deployment, not just a generic checkbox.

The [source and provider privacy review](PROVIDER_PRIVACY_REVIEW.md) documents actual consent ordering, provider-specific terms, the proposed upstream boundary and installed acceptance cases. These are unresolved gates, not cleared features.

## Candidate bilingual listing copy (not approved)

**ES — descripción breve**

Convierte mensajes y correos seleccionados en propuestas de pedidos estructuradas, revísalas y exporta el resultado. Aplicación libre y gratuita con demostración local y configuración de modelos propios.

**ES — descripción**

Message Extraction Pipeline es una herramienta para organizar pedidos a partir de mensajes. Permite revisar los datos extraídos antes de exportarlos a Excel. El modo de demostración utiliza datos ficticios y no necesita una cuenta ni un modelo de IA. Para el modo conectado, configura tus archivos y un modelo local o un proveedor compatible con tus propias credenciales; los cambios de modo y modelo se conservan y se aplican al reiniciar el servicio. Puedes importar archivos de correo EML que hayas seleccionado expresamente.

La aplicación es de código abierto y gratuita. No incluye modelos descargados ni servicios de terceros. Los proveedores externos, si eliges utilizarlos, pueden cobrarte directamente y tienen sus propias condiciones. La IA puede cometer errores: revisa los resultados antes de utilizarlos. Interfaz de escritorio inicialmente en español.

**EN — short description**

Turn selected messages and email files into structured order proposals, review them, and export the results. Free, open-source application with an offline demo and user-configured models.

**EN — description**

Message Extraction Pipeline is a tool for organizing orders from messages. Review extracted information before exporting it to Excel. Demo mode uses fictional data and needs no account or AI model. For connected mode, configure your files and either your local model or a compatible provider using your own credentials. Mode and model settings persist and take effect after restarting the service. Import selected EML email files explicitly.

The application is free and open source. It does not include downloaded models or third-party services. If you choose external providers, their own charges and terms may apply. AI can make mistakes; review results before using them. The initial desktop interface is in Spanish.

Confirm every claim against the final installed candidate. Do not copy the above into a live listing until review. Preview features need independently approved language only if actually cleared for the selected release.

## Draft privacy notice (ES / EN; requires owner and legal review)

Not a published privacy notice. Verify the final distribution, precise settings/retention, network behavior, publisher identity and an appropriate **private** rights/contact channel before adoption. Do not request private messages or credentials through public GitHub issues. Microsoft requires an accurate privacy declaration for apps that access personal information even if the publisher does not operate a backend: [Store policy §10.5](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies#105-personal-information) and [support/privacy information](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/support-info). This draft does not determine controller/processor status or lawful basis for customers' deployments.

### ES — propuesta de texto

**Qué datos trata la aplicación.** La aplicación puede tratar el contenido de mensajes y archivos de correo que selecciones o recibas a través de fuentes que hayas configurado, identificadores y datos de remitentes, fechas, propuestas de pedidos, revisiones y archivos de exportación. Las notas de voz y transcripciones pueden contener datos personales si se habilita esa función. El modo de demostración se sirve de datos ficticios y no llama a modelos externos.

**Dónde se procesan y guardan.** La aplicación funciona en tu equipo y no requiere una cuenta ni un servidor gestionado por el desarrollador. Mantiene configuración, bases de datos, catálogos, resultados y registros en el almacenamiento del usuario. La configuración de credenciales se protege mediante DPAPI del usuario de Windows; ello no cifra las bases de datos, mensajes, hojas de cálculo, registros o copias de seguridad. Protege tu cuenta, equipo, archivos y copias. Las propuestas generadas deben revisarse antes de su uso.

**Servicios opcionales.** Si configuras un modelo local, obtén el runtime y el modelo de una fuente de confianza. Si seleccionas un modelo en la nube, la aplicación envía las peticiones necesarias al destino que configures y pueden contener información personal pese a las medidas de seudonimización. La seudonimización es parcial; no equivale a anonimización. Si habilitas una integración de correo, WhatsApp Business, un intermediario HTTPS o reconocimiento de voz remoto, los servicios correspondientes pueden recibir datos conforme a la función que elijas. El reconocimiento remoto de voz puede enviar el audio original, independientemente del modelo de extracción. El proveedor, la cuenta, los cargos, las condiciones, la retención y las transferencias dependen de cada servicio. No habilites estas funciones para datos reales sin permisos y arreglos de tratamiento adecuados.

**Control y conservación.** Puedes configurar y detener el servicio, cambiar y guardar tus perfiles, decidir qué archivos importar y revisar las propuestas. Los cambios de configuración se aplican tras el reinicio. Desconectar u olvidar una credencial local no revoca los permisos en el proveedor ni elimina los datos ya importados. Los datos pueden permanecer en bases de datos, exportaciones, archivos originales, copias, servicios externos o según el ciclo de vida de Windows. La aplicación no automatiza de forma integral las solicitudes de acceso, rectificación, supresión o portabilidad; quien administra los datos debe revisar las copias y aplicar la conservación/supresión pertinente. Verifica y documenta el comportamiento exacto de desinstalación y actualización antes de publicar.

**Soporte y derechos.** No incluyas datos de clientes, credenciales ni archivos de configuración en solicitudes públicas de soporte. Microsoft Store y las plataformas de terceros tienen sus propios avisos. Para consultas privadas de privacidad o derechos relativas a información facilitada al desarrollador: [canal privado de contacto que debe aprobar el titular]. Para datos gestionados por una empresa o un proveedor externo, utiliza el canal de la organización que los gestione. [Identificación y datos de contacto del titular pendientes de verificar y completar para la publicación].

### EN — proposed text

**Information handled by the app.** The app may process message bodies and email files you select or receive through configured sources, sender identifiers, dates, order proposals, review records and exports. Voice notes and transcripts can contain personal information if enabled. Demo mode uses fictional data and does not call external AI models.

**Processing and storage.** The app runs on your computer and does not require an account or server operated by the developer. It maintains settings, databases, catalogs, results and logs in user storage. Credentials in application settings are protected by Windows current-user DPAPI; this does not encrypt databases, messages, spreadsheets, logs or backups. Secure your account, device, files and backups. Review generated proposals before using them.

**Optional external services.** Obtain a trusted local runtime and model if you choose local inference. If you select a cloud model, necessary requests are sent to the destination you configure and may contain personal information despite pseudonymization safeguards. Pseudonymization is partial, not anonymization. If email integration, WhatsApp Business, an HTTPS intermediary or remote speech recognition is enabled, those services may receive data according to your selected function. Remote speech recognition can send original voice data independently of the extraction model. Accounts, charges, terms, retention and transfers depend on each service. Do not enable actual personal-data processing without suitable permissions and processing arrangements.

**Controls and retention.** Configure and stop the service, choose saved profiles, select files, and review proposals. Saved configuration changes take effect after restart. Disconnecting or forgetting a local credential does not revoke permissions at the provider or delete imported data. Data may remain in databases, exports, original files, backups, external services or according to Windows package lifecycle behavior. The app does not comprehensively automate access, correction, erasure or portability requests; the data administrator must review copies and apply appropriate retention/deletion. Verify and document actual uninstall and update behavior before publication.

**Support and rights.** Do not include customer information, credentials or configuration files in public support requests. Microsoft Store and third-party platforms have their own notices. For private privacy/rights inquiries concerning information provided to the developer: [publisher-approved private contact channel required]. For information administered by a business or external provider, contact the organization that controls it. [Publisher identification and applicable contact information must be verified and completed before publication].

Review actual deployed features, optional pilot gating, provider and Microsoft terms, applicable legal requirements and required disclosures. Replace both unresolved contact fields and the draft-only uninstall sentence with factual, installed evidence; publish the approved notice using the hub's existing public privacy path, not a new server. Terms of use remain separate from MIT: draft scope is the free software, user-provided services/charges, authorized data use and review of AI output; do not restrict rights granted by the open-source licenses or assume a blanket disclaimer overrides applicable consumer rights.

## Artwork and installed acceptance

Use one original static square PNG master (600–4096 px, approved by the owner and with documented rights). Concept proposal: a clean, high-contrast message bubble and a small ordered grid, legible at 44 px, without WhatsApp, Gmail, Outlook or other provider marks or claims of affiliation. No actual approved logo is supplied yet. The [artwork recipe](README.md#private-package-stage-and-artwork) derives package logo variants and the separate 300 px listing icon. Visually inspect all sizes, contrast, alpha and light/dark presentation. No stock or screenshot fabrication. [Microsoft listing image guidance](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/screenshots-and-images) documents listing sizes and format; capture real PNG screenshots from an authorized installed synthetic run, desktop 1366×768 or larger. Suggested genuine views/captions: launcher and demo; persistent model profile and restart notice (no keys visible); selected synthetic message review; Excel export. Make captions and image alternatives in each listing language. Do not promise locale translation based on a translated listing.

| Acceptance | Required observed result |
| --- | --- |
| Clean install/launch | Actual signed test package, standard Windows user, Start entry, no admin prompt, no unexpected startup service, read-only install, state stored in actual intended per-user area. |
| Local-only default | Fresh demo, service start/stop, local browser sign-in, synthetic review and export, no model/service network calls or external credentials. Test no port left after close. |
| Persistent controls | Save local/cloud and demo/connected changes while running, visible active versus pending settings, restart both directions, separate data, DPAPI state with no plaintext key; test wrong/corrupted state and unavailable trusted local runtime. |
| Input/AI boundary | Synthetic EML, signed loopback import, explicit cloud consent/denial, budget counters stable across restart, no automatic downloads/paid probe, manual review. Separately test approved pilots (webhook-only port, account isolation, disconnect, external audio process/browser DLL behavior). |
| Accessibility | Keyboard focus and complete primary flow, visible labels at normal and increased display scaling, contrast, useful error and cancellation paths. |
| Upgrade/rollback | Separately approved exact version update with prior synthetic state, retained export/backup, preserve intended DPAPI/data and service settings, document incompatible downgrade and recovery. No destructive tests on production data. |
| Uninstall/offboarding | Observe actual package data/credential lifecycle and any remaining external data, no process/listener after uninstall, provider revocation separate; document deletion or persistence and user instructions. |

Use a trusted private builder and approved test distribution through existing hub procedures. No weakening signing policy, no public binary upload, no live external account test, no device/API data without specific authorization. Pending genuine identity, product approval, final integrated source, runtime/rights, build and test environment block real staging/pack/submission; the synthetic staging/asset tests only establish the portable recipe behavior.


### 2026-12-24: additional distribution and authentication decisions pending

See [policy review §8](RELEASE_POLICY_DECISION.md#8-follow-up-2026-12-24-external-credentials-delegated-authentication-and-external-runtime). The proposed Store candidate has separately installed local model/runtime (declare at start of actual description under §10.2.4; verify rights, supported model/requirements and reviewer test). True local processing, not cloud relayed over loopback. Optional external authentication proposal is not implemented or approved: never claim MEP cannot access credentials from a path/vault/token if it makes the authenticated call. Review company-account determination, §10.8.3, live-genAI applicability, actual Partner Center disclosure and a usable owner-approved private report channel under §11.16. Report action must not copy real input, original messages or secrets to the developer by default. No change to prior diagnostic pin, candidate artifact, public listing, privacy notice or scope.
