# Olay inceleme mimarisi

Canlı erken uyarı `project/app/pipeline.py` içindedir ve bu modül onu çağırmaz. Yeni kod `project/app/incident_analysis/` altındadır. Arayüz teknolojisi mevcut uygulamayla aynıdır: Tkinter.

```mermaid
flowchart LR
    subgraph sunum [Sunum]
        Panel[Canlı panel]
        Inceleme[Olay inceleme ekranı]
    end
    subgraph uygulama [Uygulama]
        Olay[IncidentService]
        Video[VideoSourceService]
        Senkron[VideoSynchronizationService]
        Is[AnalysisJobService]
        Rapor[ReportService]
    end
    subgraph analiz [Analiz]
        Zaman[TemporalAnalysisService]
    end
    subgraph altyapi [Altyapı]
        SQLite[(SQLite)]
        Pose[PoseDetector]
        Takip[CentroidTrackerAdapter]
    end
    Panel -->|import_alert_clip| Video
    Inceleme --> Olay
    Inceleme --> Is
    Is --> Pose
    Is --> Takip
    Is --> Zaman
    Olay --> SQLite
    Video --> SQLite
    Senkron --> SQLite
    Rapor --> SQLite
```

Domain katmanı Tkinter, OpenCV ve Ultralytics import etmez. Pose modeli yalnızca analiz iş parçacığında, dosya diskte varsa yüklenir.

## Veri akışı

```mermaid
flowchart TD
    Dosya[Video dosyası] --> IncelemeMeta[Probe ve SHA-256]
    IncelemeMeta --> Kare[Kare kare okuma]
    Kare --> Pose[YOLO Pose]
    Pose --> Takip[Kamera başına centroid takip]
    Takip --> Ornek[İz örnekleri]
    Ornek --> Gozlem[Zaman aralığı gözlemleri]
    Gozlem --> Kayit[SQLite olay kaydı]
    Kayit --> Operator[Doğrula veya reddet]
    Operator --> Rapor[JSON CSV PDF]
```

## Olay oluşturma

```mermaid
sequenceDiagram
    participant Op as Operatör
    participant UI as İnceleme ekranı
    participant Svc as IncidentService
    participant DB as SQLite
    Op->>UI: Başlık, tarih, numara
    UI->>Svc: create
    Svc->>DB: incidents + audit
    Svc-->>UI: INC-00N
```

## Çoklu kamera senkronu

```mermaid
flowchart TD
    Kaynak[Kaynak saatleri] --> Oneri[Metadata, işaret veya görüntü önerisi]
    Oneri --> Durum{Durum}
    Durum -->|PROPOSED veya INSUFFICIENT| Ayri[Ayrı saat]
    Durum -->|CONFIRMED| Ortak[Ortak zaman çizelgesi]
```

## Operatör incelemesi

```mermaid
flowchart TD
    Oto[Otomatik gözlem PENDING] --> Karar{Operatör}
    Karar -->|Doğrula| Onay[CONFIRMED]
    Karar -->|Reddet| Red[REJECTED]
    Karar -->|Belirsiz| Belirsiz[UNCERTAIN]
    Onay --> Rapor[Doğrulanan bölüm]
    Oto --> Bekleyen[Bekleyen bölüm]
```

Servisler: `IncidentService`, `VideoSourceService`, `VideoSynchronizationService`, `AnalysisJobService`, `TrackReviewService`, `EventReviewService`, `TimelineService`, `EvidenceService`, `ReportService`. Pose sağlayıcı ve takip adaptörü bu servislerin arkasındadır.
