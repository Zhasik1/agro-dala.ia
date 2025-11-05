# ML Models Directory

Бұл қалтада ONNX форматындағы ML модельдер сақталады.

## Модельдер

- `crop_classifier.onnx` - Crop recommendation модель
- `fertilizer_predictor.onnx` - Fertilizer recommendation модель (қосымша)

## Пайдалану

Модельдер автоматты түрде `app/ml/inference.py` модулі арқылы жүктеледі.

Жаңа модельді қосу үшін:
1. ONNX форматындағы файлды осы қалтаға көшіріңіз
2. `app/ml/inference.py` ішіндегі model path-ты жаңартыңыз
3. Модельді тестілеңіз

## Model Training

Модельді тренирлеу үшін бөлек pipeline қажет (MLflow + Optuna).
