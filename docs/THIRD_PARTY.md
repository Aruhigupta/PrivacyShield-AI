# Third-party licenses and attribution

The extracted Presidio snapshot was used as a local reference. PrivacyShield uses the published Presidio packages through their interfaces. Presidio is MIT-licensed, with a repository copyright held by Presidio Contributors in the inspected snapshot. Its original license and notices are reproduced under [licenses](../licenses/). [Presidio repository](https://github.com/data-privacy-stack/presidio)

| Component | Role and license location |
| --- | --- |
| Presidio Analyzer and Anonymizer | MIT. [Presidio license](../licenses/Presidio-LICENSE.txt) and [upstream notices](../licenses/Presidio-NOTICE.txt) |
| React, React DOM and Scheduler | MIT. Upstream notices preserved under [licenses](../licenses/). [React project](https://github.com/facebook/react) |
| Lucide React | ISC and Feather's MIT notice. [Lucide license](../licenses/Lucide-LICENSE.txt) |
| Tailwind CSS | MIT. [Tailwind license](../licenses/Tailwind-LICENSE.txt) |
| Inter Variable via Fontsource | Inter font family uses SIL Open Font License 1.1. [Inter license](../licenses/Inter-OFL.txt) |
| spaCy and the en_core_web_sm model | MIT, with upstream model source notices. [Model license](../licenses/Spacy-model-LICENSE.txt) and [model source notices](../licenses/Spacy-model-SOURCES.txt) |
| RapidOCR and its PaddleOCR-derived models | Apache-2.0. The application installs the model files through the RapidOCR ONNX Runtime wheel. [RapidOCR license and model attribution](https://github.com/RapidAI/RapidOCR#license) |
| pypdfium2 and PDFium | The wrapper is offered under Apache-2.0 or BSD-3-Clause. PDFium uses BSD-style terms and carries additional third-party notices. [pypdfium2 licensing](https://github.com/pypdfium2-team/pypdfium2#licensing) |
| ONNX Runtime and Pillow | Local CPU inference and image decoding. The Windows Python wheels provide their license and third-party notices. [ONNX Runtime license](https://github.com/microsoft/onnxruntime/blob/main/LICENSE) · [Pillow license](https://github.com/python-pillow/Pillow/blob/main/LICENSE) |
| FastAPI, Pydantic, Uvicorn, pypdf, Vite, and other dependencies | Installed via the project manifests. Review license files included with each upstream package before redistributing a dependency bundle. |

The Windows setup downloads dependencies from their ordinary distribution sources. The source project does not vendor Python or Node package trees. Keep the appropriate license notices if you redistribute the built application or repackage its dependencies.

