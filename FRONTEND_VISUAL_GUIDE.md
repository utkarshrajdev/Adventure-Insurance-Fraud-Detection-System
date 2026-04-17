# Frontend Architecture & Visual Guide

## 🎨 Application Layout

```
┌─────────────────────────────────────────────────────────────┐
│  INSURECHECK - Insurance Claims Platform                    │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  [Logo] InsureCheck    [Nav Links]    [User Profile] [Login]│
│                                                              │
├─────────────────────────────────────────────────────────────┤
│                        MAIN CONTENT                          │
│                                                              │
│  Depends on current page...                                 │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│  Footer                                                      │
│  Links | Copyright | Social | Contact                       │
└─────────────────────────────────────────────────────────────┘
```

## 📄 Page Layouts

### Landing Page Layout

```
┌─────────────────────────────────────────────────────┐
│                    HERO SECTION                     │
│                                                     │
│  "Insurance Claims Made Simple & Smart"            │
│  [Get Started] [Learn More]                        │
│                                                     │
│  [Large Illustration]                              │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│              FEATURES GRID (6 items)                │
│                                                     │
│  [Icon] Feature 1    [Icon] Feature 2              │
│  Description         Description                   │
│                                                     │
│  [Icon] Feature 3    [Icon] Feature 4              │
│  Description         Description                   │
│                                                     │
│  [Icon] Feature 5    [Icon] Feature 6              │
│  Description         Description                   │
└─────────────────────────────────────────────────────┘

┌──────────────────────  ──────────────────────┐
│  TECHNOLOGY SECTION   │  PERFORMANCE METRICS │
│                       │                      │
│  • ResNet50           │  Accuracy: ████ 99% │
│  • DistilBERT         │  Recall:   ████ 97% │
│  • Bi-LSTM            │  Speed:    ████ 87% │
│  • TabNet             │                      │
└──────────────────────  ──────────────────────┘

┌─────────────────────────────────────────────────────┐
│          FINAL CTA + SOCIAL PROOF                   │
│                                                     │
│  "Join 10,000+ users..."                           │
│  [Submit First Claim] [Learn More]                │
└─────────────────────────────────────────────────────┘
```

### Dashboard Layout

```
┌─────────────────────────────────────────────────────┐
│ Welcome Back, John!                                 │
│ Here's an overview of your insurance claims         │
└─────────────────────────────────────────────────────┘

┌──────────────────  ──────────────────  ─────────────────┐
│  Total Claims     │  Approved Claims  │  Pending Review  │
│  📈 12            │  ✅ 10            │  ⏱️ 1            │
└──────────────────  ──────────────────  ─────────────────┘

┌─────────────────────────────────────────────────────┐
│  RECENT CLAIMS TABLE                                │
│                                                     │
│  ID        | Type        | Date    | Amount | Status│
│  ─────────────────────────────────────────────────  │
│  CLAIM_001 | Rock Climb  | 02/18   | $15k  │ ✅   │
│  CLAIM_002 | Paraglide   | 02/19   | $45k  │ ⏱️   │
│  CLAIM_003 | Skiing      | 02/20   | $8.5k │ ⚠️   │
│                                                     │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│  🚀 Ready to File a New Claim?                      │
│  [Submit New Claim]                                 │
└─────────────────────────────────────────────────────┘
```

### Submit Claim Page - Form View

```
┌─────────────────────────────────────────────────────┐
│ Submit Insurance Claim                              │
│ Provide details about your incident                 │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│  Describe What Happened                             │
│  [Text area with placeholder]                       │
│  💡 Be specific about incident details              │
│                                                     │
│  Claim Amount ($)    | Incident Date                │
│  [Input field]       | [Date picker]                │
│                                                     │
│  Witnesses          | Hospital Visit?               │
│  [Number field]     | [Yes] [No]                    │
│                                                     │
│  Police Report?     | Equipment Age (years)         │
│  [Yes] [No]         | [Number field]                │
│                                                     │
│  📁 Supporting Documents                            │
│  ┌─────────────────────────────────────────────┐   │
│  │ Drag files here or click to upload          │   │
│  │ PDF, JPG, PNG up to 10MB                    │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  [Submit Claim Button - Full Width]                │
└─────────────────────────────────────────────────────┘
```

### Submit Claim Page - Results View

```
┌─────────────────────────────────────────────────────┐
│  ⚠️ Potential Fraud Detected                        │
│                                                     │
│  Our system has identified potential fraud         │
│  indicators in this claim.                          │
└─────────────────────────────────────────────────────┘

┌────────────────────  ───────────────────┐
│  Fraud Probability  │  Risk Tier        │
│  ████████░░░░░░░░░░│  CRITICAL ⚠️     │
│  78%                │                   │
│                     │ Confidence: 92%   │
└────────────────────  ───────────────────┘

┌─────────────────────────────────────────────────────┐
│ Analysis by Category                                │
│                                                     │
│ Visual:    ████████░░░░░░░░░░░░ 72%               │
│ Text:      ██████████░░░░░░░░░░░░ 82%             │
│ Telemetry: ███░░░░░░░░░░░░░░░░░░░ 15%             │
│ Tabular:   █████████░░░░░░░░░░░░░░ 68%            │
│                                                     │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ ⚠️ Recommended Action                               │
│                                                     │
│ This claim requires manual review by an adjuster   │
│ before approval.                                    │
│                                                     │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ Key Fraud Indicators                                │
│                                                     │
│ 🔴 High claim amount relative to coverage          │
│ 🟡 GPS track inconsistencies detected              │
│ 🟡 Multiple claims from same location              │
│ 🟡 Report filed outside normal office hours        │
│                                                     │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ [Submit Another Claim] [View Full Report]          │
└─────────────────────────────────────────────────────┘
```

## 🎨 Color Usage

### Status Indicators

```
✅ Approved        Green (#22c55e)
⏱️  Processing      Yellow (#f59e0b)
⚠️  Needs Review    Orange (#ff6b35)
❌ Rejected        Red (#ef4444)
ℹ️  Submitted       Blue (#0095ff)
```

### Component Styling

```
Primary Button:     Blue background, white text
Secondary Button:   Gray background, dark text
Danger Button:      Red background, white text

Cards:              White background, subtle shadow
Alerts:             Colored background, matching text
Badges:             Colored background with border
```

## 📐 Responsive Breakpoints

### Mobile (<640px)
```
├── Single column layout
├── Full-width buttons
├── Hamburger navigation menu
├── Stacked form fields
└── Larger touch targets
```

### Tablet (641-1024px)
```
├── 2 column grid for features
├── 2 column form layout
├── Responsive navigation
├── Table becomes card view
└── Readable font sizes
```

### Desktop (1025px+)
```
├── 3+ column grid for features
├── Multi-column forms
├── Full horizontal navigation
├── Data tables with columns
└── Optimized spacing
```

## 🔄 Component States

### Form Input States
```
Empty:       [         ]
Focused:     [_________] ← Blue outline
Filled:      [Value    ]
Error:       [         ] ← Red outline + message
Success:     [Value    ] ✓
Disabled:    [Disabled ] ← Gray, no interaction
```

### Button States
```
Default:   [Button] - Normal appearance
Hover:     [Button] - Darker/lighter shade
Active:    [Button] - Slightly pressed in
Disabled:  [Button] - Grayed out, no interaction
Loading:   [Button ⟳] - Spinner inside
```

### Card States
```
Default:   [Card with content]
Hover:     [Card] - Shadow increases
Active:    [Card] - Border highlight
Loading:   [████ Skeleton]
Error:     [Card] - Red border
```

## 🎯 User Flows

### New User Journey
```
1. Landing Page
   ↓ Click "Get Started"
2. Dashboard (empty state)
   ↓ Click "Submit New Claim"
3. Submit Claim Form
   ↓ Fill form + submit
4. Fraud Assessment Results
   ↓ View decision
5. Next steps / Submit another
```

### Returning User Journey
```
1. Dashboard
   ↓ View recent claims
   ↓ Click on specific claim OR
   ↓ Submit new claim
2. Either view details OR submit form
3. View assessment results
```

## 🎬 Animation Examples

### Page Transitions
```
Fade in: opacity 0 → 1 (200ms)
```

### Button Hover
```
Color: primary → primary-dark (200ms)
Shadow: sm → md (200ms)
```

### Status Badge
```
Pulse: opacity 1 → 0.5 → 1 (2s, infinite, for pending)
```

### Form Error
```
Shake: translateX(-4px → 4px) (200ms)
Border color: normal → red (200ms)
```

## 📱 Mobile Optimization

- Touch targets minimum 44x44px
- Bottom navigation for key actions
- Full-width buttons and inputs
- Reduced padding on mobile
- Simplified navigation (hamburger menu)
- Larger text (16px minimum)
- Single column layouts
- Swipe-friendly spacing

## ♿ Accessibility Features

- Focus indicators visible (2px blue ring)
- Keyboard navigation support (Tab, Enter, Escape)
- ARIA labels on all interactive elements
- Semantic HTML structure
- Alt text on all images
- Color contrast 4.5:1+ for text
- Skip links at top of page
- Reduced motion support

---

**Design System Version**: 1.0.0  
**Last Updated**: February 2026
