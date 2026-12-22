# Configuration

## Cornelius

Configure API credentials and service settings locally.

## VoiceTag

Required resources:
- Resemblyzer checkpoint
- pyannote models
- Hugging Face token
- Voice reference embeddings
- Writable IPC runtime directory

## Localive

Use localive.toml.example as the template.

## Security

Never publish:
- .env
- localive.toml
- Hugging Face tokens
- personal embeddings
- memories
- runtime logs

## Portability

The current production VoiceTag source contains
machine-specific paths.

Those paths must be parameterized before clean deployment.
