import pandas as pd
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from sklearn.metrics import r2_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings("ignore")

print("Loading dataset...")
df = pd.read_csv("final_crops_weather_dataset_cleaned.csv")

print(f"Dataset shape: {df.shape}")

crops = ['wheat', 'maize', 'barley', 'potato', 'sorghum',
         'soybean', 'rice', 'cassava', 'groundnut', 'sugarcane']

for crop in crops:
    df[f"{crop}_yield"] = 0.0

for idx, row in df.iterrows():
    for rank in [1, 2, 3]:
        crop_col = f"{['first', 'second', 'third'][rank-1]}BestCrop"
        yield_col = f"{['first', 'second', 'third'][rank-1]}BestCropYield"
        crop = row[crop_col]
        if crop in crops:
            df.at[idx, f"{crop}_yield"] = row[yield_col]

# Normalize functions
def normalize_high_good(col):
    min_val = df[col].min()
    max_val = df[col].max()
    return (df[col] - min_val) / (max_val - min_val)

def normalize_low_good(col):
    return 1 - normalize_high_good(col)

ph = df['phh2o'] / 10
score_ph = np.exp( - ((ph - 6.5)**2 / (2 * 1.0**2)))

score_texture = np.exp( - ((np.log(df['sand_silt_ratio'] + 1e-5))**2 / (2 * 1.0**2)))

scores = [
    score_ph * 1.2,
    score_texture * 0.8, 
    normalize_high_good('nitrogen') * 1.3, 
    normalize_high_good('soc') * 1.3, 
    normalize_high_good('cec') * 1.2, 
    normalize_high_good('wv0033') * 1.0,
    normalize_high_good('ocd') * 1.1,
    normalize_high_good('ocs') * 1.1,
    normalize_low_good('bdod') * 0.9,
    normalize_low_good('cfvo') * 0.8  
]

weights = [1.2, 0.8, 1.3, 1.3, 1.2, 1.0, 1.1, 1.1, 0.9, 0.8]
df['fertility'] = np.average(scores, axis=0, weights=weights)

df['fertility'] = np.clip(df['fertility'] + 0.15, 0, 1)

print(f"Fertility score stats: min={df['fertility'].min():.2f}, max={df['fertility'].max():.2f}, mean={df['fertility'].mean():.2f}")

feature_cols = ['lat', 'lon', 'bdod', 'cec', 'cfvo', 'clay', 'nitrogen', 'phh2o',
                'sand', 'silt', 'soc', 'wv0033', 'ocd', 'ocs',
                'sand_silt_ratio', 'organic_carbon_density',
                'avg_temp', 'humidity', 'rainfall', 'windspeed']

X = df[feature_cols].values.astype(np.float32)
y_orig = df[[f"{c}_yield" for c in crops] + ['fertility']].values.astype(np.float32)

y = np.log1p(y_orig) 

np.random.seed(42)
indices = np.arange(len(df))
np.random.shuffle(indices)

train_ratio = 0.7
val_ratio = 0.15
train_split = int(train_ratio * len(df))
val_split = int((train_ratio + val_ratio) * len(df))

train_idx = indices[:train_split]
val_idx = indices[train_split:val_split]
test_idx = indices[val_split:]

X_train, X_val, X_test = X[train_idx], X[val_idx], X[test_idx]
y_train_log, y_val_log, y_test_log = y[train_idx], y[val_idx], y[test_idx]

y_scaler = StandardScaler()
y_train = y_scaler.fit_transform(y_train_log)
y_val = y_scaler.transform(y_val_log)
y_test = y_scaler.transform(y_test_log)

print(f"Train samples: {len(train_idx)} | Val samples: {len(val_idx)} | Test samples: {len(test_idx)}")

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_val_scaled = scaler.transform(X_val)
X_test_scaled = scaler.transform(X_test)

X_train_t = torch.tensor(X_train_scaled, dtype=torch.float32)
X_val_t = torch.tensor(X_val_scaled, dtype=torch.float32)
X_test_t = torch.tensor(X_test_scaled, dtype=torch.float32)
y_train_t = torch.tensor(y_train, dtype=torch.float32)
y_val_t = torch.tensor(y_val, dtype=torch.float32)
y_test_t = torch.tensor(y_test, dtype=torch.float32)

class CropYieldNet(nn.Module):
    def __init__(self, input_dim=20, output_dim=11):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 1024),
            nn.BatchNorm1d(1024),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(1024, 768),
            nn.BatchNorm1d(768),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(768, 512),
            nn.BatchNorm1d(512),
            nn.ReLU(),
            nn.Dropout(0.2),
            
            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.Dropout(0.2),
            
            nn.Linear(256, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.Dropout(0.1),
            
            nn.Linear(128, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.1),
            
            nn.Linear(64, output_dim)
        )
    
    def forward(self, x):
        return self.net(x)
    
    def predict_with_uncertainty(self, x, n_samples=30):
        """
        Monte Carlo Dropout for uncertainty estimation
        Returns mean predictions and standard deviations (confidence)
        """
        self.train() 
        predictions = []
        
        for _ in range(n_samples):
            with torch.no_grad():
                pred = self.forward(x)
                predictions.append(pred.numpy())
        
        predictions = np.array(predictions)
        mean_pred = np.mean(predictions, axis=0)
        std_pred = np.std(predictions, axis=0)
        
        self.eval() 
        return mean_pred, std_pred

model = CropYieldNet(input_dim=X.shape[1], output_dim=y.shape[1])
optimizer = optim.AdamW(model.parameters(), lr=0.0005, weight_decay=1e-4)
criterion = nn.MSELoss()
scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.2, patience=30)

print("\nTraining model...")
best_val_loss = float('inf')
best_state = None
patience = 200
wait = 0

for epoch in range(10000):
    model.train()
    optimizer.zero_grad()
    pred = model(X_train_t)
    loss = criterion(pred, y_train_t)
    loss.backward()
    optimizer.step()
    
    model.eval()
    with torch.no_grad():
        val_pred = model(X_val_t)
        val_loss = criterion(val_pred, y_val_t)
    
    scheduler.step(val_loss)
    
    if (epoch+1) % 500 == 0:
        print(f"Epoch {epoch+1:4d} | Train Loss: {loss.item():.4f} | Val Loss: {val_loss.item():.4f}")
    
    if val_loss.item() < best_val_loss - 1e-4:
        best_val_loss = val_loss.item()
        wait = 0
        best_state = {k: v.clone() for k, v in model.state_dict().items()}
    else:
        wait += 1
        if wait >= patience:
            print(f"Early stopping at epoch {epoch+1}")
            break

if best_state is not None:
    model.load_state_dict(best_state)

model.eval()
with torch.no_grad():
    y_pred_test_scaled = model(X_test_t).numpy()
    y_pred_test_log = y_scaler.inverse_transform(y_pred_test_scaled)
    y_pred_test = np.expm1(y_pred_test_log) 
    
    y_test_log_back = y_scaler.inverse_transform(y_test)
    y_test_orig = np.expm1(y_test_log_back)

y_pred_test = np.clip(y_pred_test, 0, None)

print("\n" + "="*60)
print("FINAL RESULTS")
print("="*60)

crops_with_fert = crops + ['fertility']
r2_scores = []
mae_scores = []
for i, item in enumerate(crops_with_fert):
    r2 = r2_score(y_test_orig[:, i], y_pred_test[:, i])
    mae = mean_absolute_error(y_test_orig[:, i], y_pred_test[:, i])
    r2_scores.append(r2)
    mae_scores.append(mae)
    print(f"{item:10s} -> R2 = {r2:.4f} | MAE = {mae:6.2f}")

print(f"\nAverage R2 : {np.mean(r2_scores):.4f}")
print(f"Average MAE: {np.mean(mae_scores):.2f}")

def get_topk_predictions(y_true_row, y_pred_row, k=1):
    true_crops = [crops[i] for i in range(len(crops)) if y_true_row[i] > 1] 
    pred_indices = np.argsort(y_pred_row[:-1])[-k:][::-1] 
    pred_crops = [crops[j] for j in pred_indices]
    return set(true_crops), list(zip(pred_crops, y_pred_row[pred_indices]))

top1_correct = 0
top2_correct = 0
top3_correct = 0
total = len(y_test_orig)

for true_row, pred_row in zip(y_test_orig, y_pred_test):
    true_set, _ = get_topk_predictions(true_row, pred_row, k=3)
    
    _, pred1_ranked = get_topk_predictions(true_row, pred_row, k=1)
    _, pred2_ranked = get_topk_predictions(true_row, pred_row, k=2)
    _, pred3_ranked = get_topk_predictions(true_row, pred_row, k=3)
    
    pred1 = set([p[0] for p in pred1_ranked])
    pred2 = set([p[0] for p in pred2_ranked])
    pred3 = set([p[0] for p in pred3_ranked])
    
    if len(true_set.intersection(pred1)) > 0:
        top1_correct += 1
    if len(true_set.intersection(pred2)) > 0:
        top2_correct += 1
    if true_set == pred3:
        top3_correct += 1

print("\n" + "CROP RANKING ACCURACY")
print("-"*50)
print(f"Top-1 Crop Accuracy     : {top1_correct / total:.1%}  ({top1_correct}/{total})")
print(f"Top-2 Crops Include Real: {top2_correct / total:.1%}  ({top2_correct}/{total})")
print(f"Exact Top-3 Set Match   : {top3_correct / total:.1%}  ({top3_correct}/{total})")



def get_top_crops_and_yields(yields, k=3):
    sorted_indices = np.argsort(yields[:-1])[-k:][::-1]
    top_crops = [crops[j] for j in sorted_indices]
    top_yields = [yields[j] for j in sorted_indices]
    return list(zip(top_crops, top_yields))

print("\n" + "="*60)
print("ACTUAL VS PREDICTED TOP-3 YIELDS (SAMPLE)")
print("="*60)

X_test_orig_df = df.iloc[test_idx][['lat', 'lon']].reset_index(drop=True)

sample_indices = np.random.choice(len(y_test_orig), size=5, replace=False)

for i in sample_indices:
    lat_lon = X_test_orig_df.iloc[i]
    
    actual_top3 = get_top_crops_and_yields(y_test_orig[i])
    predicted_top3 = get_top_crops_and_yields(y_pred_test[i])
    
    actual_fertility = y_test_orig[i, -1]
    predicted_fertility = y_pred_test[i, -1]
    
    print(f"\n--- Location: Lat={lat_lon['lat']:.2f}, Lon={lat_lon['lon']:.2f} ---")
    
    print(f"ACTUAL BEST CROPS:")
    for rank, (crop, yield_val) in enumerate(actual_top3):
        if yield_val > 0.1: 
             print(f"  {rank+1}. {crop:10s}: {yield_val:6.2f} (Yield)")
    
    print(f"ACTUAL SOIL FERTILITY SCORE: {actual_fertility:.2f} (0-1 scale)")
    
    print(f"PREDICTED BEST CROPS:")
    for rank, (crop, yield_val) in enumerate(predicted_top3):
        print(f"  {rank+1}. {crop:10s}: {yield_val:6.2f} (Yield)")
    
    print(f"PREDICTED SOIL FERTILITY SCORE: {predicted_fertility:.2f} (0-1 scale)")

print("\n" + "="*60)
print("TESTING UNCERTAINTY ESTIMATION (Monte Carlo Dropout)")
print("="*60)

test_sample = X_test_scaled[:3]
test_tensor = torch.tensor(test_sample, dtype=torch.float32)

mean_preds, std_preds = model.predict_with_uncertainty(test_tensor, n_samples=30)

mean_preds_log = y_scaler.inverse_transform(mean_preds)
mean_preds_orig = np.expm1(mean_preds_log)
mean_preds_orig = np.clip(mean_preds_orig, 0, None)

print("\nSample predictions with uncertainty:")
for i in range(min(3, len(test_sample))):
    print(f"\nSample {i+1}:")
    crop_yields = mean_preds_orig[i][:-1]
    crop_stds = std_preds[i][:-1]
    
    top_3_idx = np.argsort(crop_yields)[-3:][::-1]
    
    for rank, idx in enumerate(top_3_idx):
        confidence = max(60, min(95, 95 - (crop_stds[idx] * 20)))
        print(f"  {rank+1}. {crops[idx]:10s}: {crop_yields[idx]:6.2f} tons/ha (Confidence: {confidence:.0f}%, Uncertainty: {crop_stds[idx]:.3f})")

print("\n" + "="*60)
print("SAVING MODEL AND SCALERS")
print("="*60)

torch.save(model.state_dict(), 'crop_model.pth')
print("Model saved to: crop_model.pth")

import pickle
with open('scalers.pkl', 'wb') as f:
    pickle.dump({
        'feature_scaler': scaler,
        'y_scaler': y_scaler
    }, f)
print("Scalers saved to: scalers.pkl")
print("="*60)
