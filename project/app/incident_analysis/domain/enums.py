from enum import Enum


class IncidentStatus(str, Enum):
    OPEN = "OPEN"
    IN_REVIEW = "IN_REVIEW"
    ARCHIVED = "ARCHIVED"


class ReviewStatus(str, Enum):
    AUTO = "AUTO_OBSERVATION"
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    INSUFFICIENT = "INSUFFICIENT"
    UNCERTAIN = "UNCERTAIN"


class ObservationType(str, Enum):
    WALKING = "WALKING"
    RUNNING_LIKE = "RUNNING_LIKE"
    STOPPED = "STOPPED"
    DIRECTION_CHANGE = "DIRECTION_CHANGE"
    APPROACH = "APPROACH"
    SEPARATION = "SEPARATION"
    SUDDEN_ARM = "SUDDEN_ARM"
    SUDDEN_LEG = "SUDDEN_LEG"
    POSSIBLE_CONTACT = "POSSIBLE_CONTACT"
    POSTURE_CHANGE = "POSTURE_CHANGE"
    FALL_LIKE = "FALL_LIKE"
    NEAR_GROUND = "NEAR_GROUND"
    INACTIVITY = "INACTIVITY"
    CLUSTERING = "CLUSTERING"
    GROUP_SEPARATION = "GROUP_SEPARATION"
    UNCERTAIN_MOTION = "UNCERTAIN_MOTION"
    MISSING_OBSERVATION = "MISSING_OBSERVATION"


class SyncState(str, Enum):
    UNKNOWN = "UNKNOWN"
    PROPOSED = "PROPOSED"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    INSUFFICIENT = "INSUFFICIENT"


class VideoHealth(str, Enum):
    OK = "OK"
    METADATA_INCOMPLETE = "METADATA_INCOMPLETE"
    UNSUPPORTED = "UNSUPPORTED"
    CORRUPT = "CORRUPT"
    INTERRUPTED = "INTERRUPTED"
    MISSING = "MISSING"


class RunStatus(str, Enum):
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    PARTIAL = "PARTIAL"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


OBSERVATION_TEXT_TR = {
    ObservationType.WALKING.value: "Yürüme ile uyumlu yer değiştirme gözlemlendi.",
    ObservationType.RUNNING_LIKE.value: "Koşma benzeri hızlı yer değiştirme gözlemlendi.",
    ObservationType.STOPPED.value: "Belirgin yer değiştirmenin durduğu gözlemlendi.",
    ObservationType.DIRECTION_CHANGE.value: "Hareket yönünün değiştiği gözlemlendi.",
    ObservationType.APPROACH.value: "Kişi izleri arasındaki mesafenin azaldığı gözlemlendi.",
    ObservationType.SEPARATION.value: "Kişi izleri arasındaki mesafenin arttığı gözlemlendi.",
    ObservationType.SUDDEN_ARM.value: "Ani kol hareketi ile uyumlu bir değişim gözlemlendi.",
    ObservationType.SUDDEN_LEG.value: "Ani bacak hareketi ile uyumlu bir değişim gözlemlendi.",
    ObservationType.POSSIBLE_CONTACT.value: (
        "Olası fiziksel etkileşim gözlemlendi. Yakınlık tek başına temas sayılmadı. "
        "Bu kayıt temasın kesin tespiti değildir."
    ),
    ObservationType.POSTURE_CHANGE.value: "Ani duruş değişikliği gözlemlendi.",
    ObservationType.FALL_LIKE.value: "Düşme benzeri bir duruş ve yükseklik değişimi gözlemlendi.",
    ObservationType.NEAR_GROUND.value: "Yere yakın bir pozisyon gözlemlendi. Bu yorum kamera açısına bağlıdır.",
    ObservationType.INACTIVITY.value: "Uzun süreli hareketsizlik gözlemlendi.",
    ObservationType.CLUSTERING.value: "Üç veya daha fazla kişi izinin birbirine yakın durduğu gözlemlendi.",
    ObservationType.GROUP_SEPARATION.value: "Yakın duran kişi izlerinin birbirinden ayrıldığı gözlemlendi.",
    ObservationType.UNCERTAIN_MOTION.value: "Bu aralık bir hareket türüne sınıflandırılmadı.",
    ObservationType.MISSING_OBSERVATION.value: "Bu aralıkta geçerli gözlem yok. Eksik aralık için hareket üretilmedi.",
}

REVIEW_TEXT_TR = {
    ReviewStatus.AUTO.value: "Otomatik gözlem",
    ReviewStatus.PENDING.value: "İnceleme bekliyor",
    ReviewStatus.CONFIRMED.value: "Operatör tarafından doğrulandı",
    ReviewStatus.REJECTED.value: "Operatör tarafından reddedildi",
    ReviewStatus.INSUFFICIENT.value: "Görüntü yetersiz",
    ReviewStatus.UNCERTAIN.value: "Belirsiz",
}

BAND_TEXT_TR = {
    "low": "Düşük",
    "medium": "Orta",
    "high": "Yüksek",
    "unknown": "Bilinmiyor",
    "not_applicable": "Uygulanamaz",
    "operator_confirmed": "Operatör onayladı",
    "not_synchronized": "Senkron değil",
}
