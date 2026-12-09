import i18n from "i18next";
import { initReactI18next } from "react-i18next";

export const SUPPORTED_LANGUAGES = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी (Hindi)" },
  { code: "or", label: "ଓଡ଼ିଆ (Odia)" },
  { code: "ta", label: "தமிழ் (Tamil)" },
  { code: "te", label: "తెలుగు (Telugu)" },
  { code: "bn", label: "বাংলা (Bengali)" },
  { code: "mr", label: "मराठी (Marathi)" },
  { code: "ml", label: "മലയാളം (Malayalam)" },
  { code: "kn", label: "ಕನ್ನಡ (Kannada)" },
  { code: "gu", label: "ગુજરાતી (Gujarati)" },
  { code: "pa", label: "ਪੰਜਾਬੀ (Punjabi)" },
];

const en = {
  brand: "FRA Atlas",
  brandSub: "Forest Rights Act & Decision Support Portal",
  nav: {
    home: "Home",
    atlas: "Atlas",
    claims: "Claims",
    forms: "Forms",
    digitization: "Digitization",
    communities: "Communities",
    guidance: "Guidance",
    analytics: "Analytics",
    reports: "Reports",
    tasks: "Tasks",
  },
  auth: {
    login: "Officer Sign In",
    logout: "Sign Out",
    guest: "Public Read-Only",
    role: "Role",
  },
  atlas: {
    locationSelection: "Location Selection",
    state: "State",
    district: "District",
    block: "Block",
    village: "Village",
    selectState: "All States / Select State",
    selectDistrict: "All Districts / Select District",
    selectBlock: "Select Block",
    selectVillage: "Select Village",
    apply: "Apply Filters",
    reset: "Reset",
    mapView: "Map View",
    view2d: "2D",
    view3d: "3D",
    mapLayers: "Map Layers",
    mapTools: "Map Tools",
    measureDistance: "Measure Distance",
    measureArea: "Measure Area",
    elevationProfile: "Elevation Profile",
    print: "Print Map",
    legend: "Legend",
    generateReport: "Generate Report",
    villageIntel: "Geospatial Intelligence",
    tabs: {
      overview: "Overview",
      fra: "FRA Details",
      resources: "Resources",
      schemes: "Schemes",
      insights: "AI Insights",
    },
    charts: {
      elevation: "Elevation Profile",
      landUse: "Land Use Distribution",
      beneficiaries: "FRA Claims & Titles",
      activities: "Recent Activities",
    },
  },
  common: {
    advisoryNote: "AI & Rules outputs are strictly advisory. Final decisions require Gram Sabha / SDLC / DLC officer verification.",
    rule12aNote: "Statutory Rule 12A Safeguard: Missing documents never auto-reject a claim.",
    loading: "Loading verified records...",
    noData: "No verified records imported for this filter yet.",
    downloadPdf: "Download PDF",
    downloadExcel: "Download Excel",
    downloadCsv: "Download CSV",
  },
};

const hi = {
  brand: "एफआरए एटलस (FRA Atlas)",
  brandSub: "वन अधिकार अधिनियम भू-स्थानिक निर्णय सहायता प्रणाली",
  nav: {
    home: "मुख्य पृष्ठ",
    atlas: "एटलस (GIS)",
    claims: "दावे",
    forms: "प्रपत्र (Forms)",
    digitization: "डिजिटलीकरण (OCR)",
    communities: "समुदाय",
    guidance: "दिशानिर्देश",
    analytics: "विश्लेषण",
    reports: "रिपोर्ट",
    tasks: "कार्य",
  },
  auth: {
    login: "अधिकारी लॉगिन",
    logout: "लॉगआउट",
    guest: "सार्वजनिक पठन मोड",
    role: "भूमिका",
  },
  atlas: {
    locationSelection: "स्थान चयन",
    state: "राज्य",
    district: "जिला",
    block: "ब्लॉक / तहसील",
    village: "ग्राम",
    selectState: "सभी राज्य / राज्य चुनें",
    selectDistrict: "सभी जिले / जिला चुनें",
    selectBlock: "ब्लॉक चुनें",
    selectVillage: "ग्राम चुनें",
    apply: "फ़िल्टर लागू करें",
    reset: "रीसेट",
    mapView: "मानचित्र दृश्य",
    view2d: "2D",
    view3d: "3D",
    mapLayers: "मानचित्र परतें",
    mapTools: "मानचित्र उपकरण",
    measureDistance: "दूरी मापें",
    measureArea: "क्षेत्रफल मापें",
    elevationProfile: "ऊंचाई प्रोफ़ाइल",
    print: "प्रिंट",
    legend: "संकेत सूची",
    generateReport: "रिपोर्ट बनाएं",
    villageIntel: "भू-स्थानिक विवरण",
    tabs: {
      overview: "सारांश",
      fra: "FRA विवरण",
      resources: "संसाधन",
      schemes: "योजनाएं",
      insights: "AI सुझाव",
    },
    charts: {
      elevation: "ऊंचाई प्रोफ़ाइल",
      landUse: "भूमि उपयोग वितरण",
      beneficiaries: "दावे एवं पट्टे वितरण",
      activities: "हालिया गतिविधियाँ",
    },
  },
  common: {
    advisoryNote: "AI और नियम केवल सलाहकार हैं। अंतिम निर्णय ग्राम सभा / SDLC / DLC सत्यापन पर निर्भर है।",
    rule12aNote: "नियम 12A सुरक्षा: दस्तावेज़ों की कमी से दावा स्वतः अस्वीकृत नहीं होता।",
    loading: "डेटाबेस से डेटा लोड हो रहा है...",
    noData: "इस चयन के लिए कोई सत्यापित रिकॉर्ड उपलब्ध नहीं है।",
    downloadPdf: "PDF डाउनलोड",
    downloadExcel: "Excel डाउनलोड",
    downloadCsv: "CSV डाउनलोड",
  },
};

const or_IN = {
  brand: "FRA ଆଟଲାସ୍",
  brandSub: "ଜଙ୍ଗଲ ଅଧିକାର ଆଇନ ଭୂ-ସ୍ଥାନିକ ନିଷ୍ପତ୍ତି ସହାୟତା",
  nav: {
    home: "ମୂଳ ପୃଷ୍ଠା",
    atlas: "ଆଟଲାସ୍",
    claims: "ଦାବି",
    forms: "ଫର୍ମ",
    digitization: "ଡିଜିଟାଇଜେସନ୍",
    communities: "ସମ୍ପ୍ରଦାୟ",
    guidance: "ମାର୍ଗଦର୍ଶିକା",
    analytics: "ବିଶ୍ଳେଷଣ",
    reports: "ରିପୋର୍ଟ",
    tasks: "କାର୍ଯ୍ୟ",
  },
  atlas: {
    locationSelection: "ସ୍ଥାନ ଚୟନ",
    state: "ରାଜ୍ୟ",
    district: "ଜିଲ୍ଲା",
    block: "ବ୍ଲକ୍",
    village: "ଗ୍ରାମ",
    mapView: "ମାନଚିତ୍ର ଦୃଶ୍ୟ",
    mapLayers: "ମାନଚିତ୍ର ସ୍ତର",
    mapTools: "ମାନଚିତ୍ର ଉପକରଣ",
    measureDistance: "ଦୂରତା ମାପ",
    measureArea: "କ୍ଷେତ୍ରଫଳ ମାପ",
    elevationProfile: "ଉଚ୍ଚତା ପ୍ରୋଫାଇଲ୍",
    print: "ପ୍ରିଣ୍ଟ",
    legend: "ସଙ୍କେତ",
    generateReport: "ରିପୋର୍ଟ ତିଆରି",
    villageIntel: "ଗ୍ରାମ/ଜିଲ୍ଲା ସୂଚନା",
    tabs: { overview: "ସାରାଂଶ", fra: "FRA ତଥ୍ୟ", resources: "ସମ୍ପଦ", schemes: "ଯୋଜନା", insights: "AI ପରାମର୍ଶ" },
  },
};

const ta = {
  brand: "FRA அட்லஸ்",
  nav: {
    home: "முகப்பு",
    atlas: "அட்லஸ்",
    claims: "கோரிக்கைகள்",
    forms: "படிவங்கள்",
    digitization: "டிஜிட்டல் மயமாக்கல்",
    communities: "சமூகங்கள்",
    guidance: "வழிகாட்டுதல்",
    analytics: "பகுப்பாய்வு",
    reports: "அறிக்கைகள்",
    tasks: "பணிகள்",
  },
};

const te = {
  brand: "FRA అట్లాస్",
  nav: {
    home: "హోమ్",
    atlas: "అట్లాస్",
    claims: "హక్కులు",
    forms: "ఫారమ్‌లు",
    digitization: "డిజిటైజేషన్",
    communities: "సముదాయాలు",
    guidance: "మార్గదర్శకాలు",
    analytics: "విశ్లేషణ",
    reports: "నివేదికలు",
    tasks: "విధులు",
  },
};

const bn = {
  brand: "FRA অ্যাটলাস",
  nav: {
    home: "হোম",
    atlas: "অ্যাটলাস",
    claims: "দাবি",
    forms: "ফর্ম",
    digitization: "ডিজিটাইজেশন",
    communities: "সম্প্রদায়",
    guidance: "নির্দেশিকা",
    analytics: "বিশ্লেষণ",
    reports: "প্রতিবেদন",
    tasks: "কাজ",
  },
};

const mr = {
  brand: "FRA अ‍ॅटलस",
  nav: {
    home: "मुख्यपृष्ठ",
    atlas: "अ‍ॅटलस",
    claims: "दावे",
    forms: "फॉर्म",
    digitization: "डिजिटायझेशन",
    communities: "समुदाय",
    guidance: "मार्गदर्शन",
    analytics: "विश्लेषण",
    reports: "अहवाल",
    tasks: "कामे",
  },
};

const ml = {
  brand: "FRA അറ്റ്ലസ്",
  nav: { home: "ഹോം", atlas: "അറ്റ്ലസ്", claims: "അവകാശങ്ങൾ", forms: "ഫോമുകൾ", digitization: "ഡിജിറ്റൈസേഷൻ", communities: "സമുദായങ്ങൾ", guidance: "മാർഗ്ഗനിർദ്ദേശം", analytics: "വിശകലനം", reports: "റിപ്പോർട്ടുകൾ", tasks: "ചുമതലകൾ" },
};

const kn = {
  brand: "FRA ಅಟ್ಲಾಸ್",
  nav: { home: "ಮುಖಪುಟ", atlas: "ಅಟ್ಲಾಸ್", claims: "ಹಕ್ಕುಗಳು", forms: "ಫಾರ್ಮ್‌ಗಳು", digitization: "ಡಿಜಿಟೈಸೇಶನ್", communities: "ಸಮುದಾಯಗಳು", guidance: "ಮಾರ್ಗದರ್ಶಿ", analytics: "ವಿಶ್ಲೇಷಣೆ", reports: "ವರದಿಗಳು", tasks: "ಕಾರ್ಯಗಳು" },
};

const gu = {
  brand: "FRA એટલાસ",
  nav: { home: "હોમ", atlas: "એટલાસ", claims: "દાવાઓ", forms: "ફોર્મ", digitization: "ડિજિટાઇઝેશન", communities: "સમુદાયો", guidance: "માર્ગદર્શન", analytics: "વિશ્લેષણ", reports: "અહેવાલો", tasks: "કાર્યો" },
};

const pa = {
  brand: "FRA ਐਟਲਸ",
  nav: { home: "ਹੋਮ", atlas: "ਐਟਲਸ", claims: "ਦਾਅਵੇ", forms: "ਫਾਰਮ", digitization: "ਡਿਜੀਟਾਈਜ਼ੇਸ਼ਨ", communities: "ਭਾਈਚਾਰੇ", guidance: "ਦਿਸ਼ਾ-ਨਿਰਦੇਸ਼", analytics: "ਵਿਸ਼ਲੇਸ਼ਣ", reports: "ਰਿਪੋਰਟਾਂ", tasks: "ਕੰਮ" },
};

const savedLang = typeof window !== "undefined" ? localStorage.getItem("fra_atlas_lang") || "en" : "en";

i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    hi: { translation: hi },
    or: { translation: or_IN },
    ta: { translation: ta },
    te: { translation: te },
    bn: { translation: bn },
    mr: { translation: mr },
    ml: { translation: ml },
    kn: { translation: kn },
    gu: { translation: gu },
    pa: { translation: pa },
  },
  lng: savedLang,
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});

export default i18n;
