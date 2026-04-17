# UI/UX Design Documentation

## 📋 Overview

InsureCheck is a modern, consumer-facing web application designed to make insurance claims processing transparent, fast, and user-friendly. Built with React, TypeScript, and Tailwind CSS, it leverages the power of AI-driven fraud detection while maintaining an accessible, intuitive interface for everyday users.

## 🎯 Target Audience

- **Primary**: Individual claimants (18-65 years old)
- **Secondary**: Insurance agents and adjusters
- **Accessibility**: Non-technical users with varying tech comfort levels

## 🏗️ Information Architecture

### User Journey Map

```
Landing Page
    ↓
    ├─→ New User → Dashboard → Submit Claim → Results
    └─→ Returning User → Dashboard → View History/Submit New
```

### Page Hierarchy

1. **Landing Page** (Public)
   - Entry point for new users
   - Feature showcase
   - Value proposition

2. **Dashboard** (Authenticated)
   - Claim overview
   - Status tracking
   - Quick statistics

3. **Submit Claim** (Authenticated)
   - Claim form
   - Assessment results
   - Next steps

## 🎨 Visual Design System

### Color Palette

#### Primary Colors
- **Blue (#0095ff)**: Main brand, interactive elements, trust
- **Dark Blue (#003d6b)**: Borders, subtle backgrounds

#### Status Colors
- **Green (#22c55e)**: Success, approved, legitimate
- **Red (#ef4444)**: Danger, rejected, fraud detected
- **Yellow (#f59e0b)**: Warning, needs review
- **Gray**: Neutral, disabled, secondary

#### Semantic Colors
- **Success**: #22c55e (approval, positive outcomes)
- **Warning**: #f59e0b (caution, review needed)
- **Danger**: #ef4444 (errors, high risk)
- **Info**: #0095ff (informational, secondary)

### Typography System

#### Font Family
- **Primary**: Inter (modern, highly readable)
- **Fallback**: -apple-system, BlinkMacSystemFont, Segoe UI

#### Font Hierarchy
```
H1: 2rem (32px) / Bold (700)
H2: 1.5rem (24px) / Bold (700)
H3: 1.25rem (20px) / Semibold (600)
Body: 1rem (16px) / Regular (400)
Small: 0.875rem (14px) / Regular (400)
Tiny: 0.75rem (12px) / Regular (400)
```

#### Line Heights
- Headings: 1.2 (tight for impact)
- Body: 1.6 (optimal readability)
- Small text: 1.5

### Spacing System

Uses 4px baseline grid:
- xs: 4px (0.25rem)
- sm: 8px (0.5rem)
- md: 16px (1rem)
- lg: 24px (1.5rem)
- xl: 32px (2rem)
- 2xl: 48px (3rem)

### Border Radius

- sm: 8px
- md: 12px
- lg: 16px
- xl: 20px
- full: 9999px

### Shadows

- **sm**: Subtle, micro-interactions
- **md**: Card backgrounds
- **lg**: Modals, dropdowns
- **xl**: Hero sections, featured content

### Icons

- **Library**: Lucide React (24px default)
- **Sizes**: 16px (small), 20px (medium), 24px (default), 32px (large)
- **Color**: Inherit from parent (can be overridden)

## 🖼️ Page Designs

### Landing Page

**Purpose**: Educate and convert new users

**Sections**:
1. **Navigation** (sticky)
   - Logo + brand name
   - "Get Started" CTA button
   - Responsive mobile menu

2. **Hero Section**
   - Large headline with value prop
   - Subheading
   - Dual CTA buttons
   - Illustrated graphic

3. **Features Grid** (6 items)
   - Icon + title + description
   - Responsive (3 cols desktop, 1 col mobile)
   - Hover effect (lift + shadow)

4. **Technology Section**
   - Multimodal analysis breakdown
   - Performance metrics with progress bars
   - Split layout with visuals

5. **Trust Signals**
   - Customer testimonials
   - Metrics/statistics
   - Partnership logos

6. **CTA Section**
   - Final conversion push
   - Gradient background
   - Large button

7. **Footer**
   - Links organized by category
   - Copyright info
   - Social links

### Dashboard

**Purpose**: Give users overview of their claims and account

**Components**:
1. **Header**
   - Welcome greeting
   - Brief descriptor

2. **Quick Stats** (4 cards)
   - Total claims
   - Approved
   - Pending
   - API status

3. **Recent Claims Table**
   - Sortable/filterable
   - Status badges with colors
   - Expandable rows
   - Actions column

4. **CTA Banner**
   - Encourages new submission
   - Gradient background
   - Primary button

**Interactions**:
- Hover rows for actions
- Click to view claim details
- Status color-coding for quick scan

### Submit Claim Page

**Purpose**: Capture claim information and display assessment results

**Two States**:

#### State 1: Claim Form
- **Sections**:
  - Narrative text area
  - Structured data fields
  - Document upload area
  - Submit button

- **Validation**:
  - Real-time field validation
  - Error messages appear below fields
  - Submit button disabled on errors
  - Success indicator on valid fields

#### State 2: Assessment Results
- **Sections**:
  - Header with risk icon
  - Main metrics (probability, risk tier, confidence)
  - Per-modality breakdown
  - Fraud signals (if applicable)
  - Recommended action
  - Adjuster notes
  - "Submit Another" button

## 🎭 Component Library

### Button Variants

```
Primary: Blue background, white text, hover darkens
Secondary: Gray background, dark text, hover lightens
Danger: Red background, white text, hover darkens
Ghost: Transparent, underline on hover

States:
- Default
- Hover (brightness/shadow)
- Active (scale 0.95)
- Disabled (opacity 50%, cursor not-allowed)
```

### Card Component

```
Background: White
Padding: 24px
Border: 1px solid #e5e7eb
Border-radius: 12px
Shadow: 0 4px 6px rgba(0,0,0,0.1)
```

### Badge Component

```
Variants: success, warning, danger, info
Padding: 6px 12px
Border-radius: 20px
Font-size: 14px
Font-weight: 500
Border: 1px solid (color-specific)
Background: (color-50)
```

### Status Indicator

```
Dot: 8px circle, inline
Colors: Green (approved), Yellow (processing), Red (rejected)
Label: Capitalized text
Animated: Optional pulse for pending
```

### Form Input

```
Border: 1px solid #d1d5db
Border-radius: 12px
Padding: 12px 16px
Font-size: 16px
Focus: 2px solid #0095ff ring
Placeholder: #9ca3af (lighter gray)
Disabled: #f3f4f6 background
```

## 🎬 Animations & Transitions

### Standard Timing
- Duration: 200ms for quick feedback
- Duration: 400ms for modal/page transitions
- Easing: ease-in-out

### Animation Types
- **Fade**: Opacity 0 → 1
- **Slide**: translateX/Y
- **Scale**: scale(0.95) → 1 (button clicks)
- **Pulse**: opacity pulse for loading states

### Disabled Animations
- Respect `prefers-reduced-motion` media query
- Provide fallback instant transitions

## 📱 Responsive Design

### Breakpoints
- **Mobile**: 0-640px (default)
- **Tablet**: 641-1024px (md)
- **Desktop**: 1025px+ (lg)

### Mobile-First Approach
- Build for mobile first
- Enhance progressively for larger screens
- Navigation collapses to hamburger menu on mobile

### Touch Targets
- Minimum 44x44px for buttons on mobile
- 24px minimum padding on interactive elements
- Gesture-friendly spacing

## ♿ Accessibility Features

### WCAG 2.1 Level AA Compliance

1. **Semantic HTML**
   - Use `<button>` for buttons, not `<div>`
   - Use `<nav>` for navigation
   - Use `<main>` for main content
   - Proper heading hierarchy (h1 → h2 → h3)

2. **ARIA Labels**
   - aria-label for icon buttons
   - aria-describedby for complex descriptions
   - aria-live for dynamic updates
   - role="status" for status messages

3. **Keyboard Navigation**
   - Tab order follows visual order
   - Focus indicator visible (2px blue ring)
   - Ability to navigate menu with arrow keys
   - Escape key closes modals

4. **Color Contrast**
   - Text: 4.5:1 minimum
   - UI components: 3:1 minimum
   - Checked with WCAG Color Contrast Checker

5. **Screen Reader Support**
   - All images have alt text
   - Form labels properly associated with inputs
   - Hidden decorative elements with aria-hidden
   - Skip links at top of page

6. **Reduced Motion**
   - Respect `prefers-reduced-motion` setting
   - Animations disabled for users who prefer
   - Transitions still work, just instant

## 🔒 Security & Privacy UX

1. **Data Privacy**
   - Clear indication of what data is collected
   - Privacy link in footer
   - Secure connection indicator

2. **Error Messages**
   - Generic messages (don't leak system info)
   - Actionable guidance for users
   - Clear call-to-action for support

3. **Form Security**
   - No auto-fill sensitive data
   - Client-side validation in addition to server
   - Clear success/error states

## 📊 Loading States

### Skeleton Screens
- Show content shape while loading
- Gray placeholder boxes
- Subtle pulse animation
- Maintain layout (no CLS)

### Progress Indicators
- Linear progress bar for file uploads
- Spinner for form submission
- "Processing..." text with animated dots
- Estimated time remaining if available

### Empty States
- Friendly illustration or icon
- Clear headline
- Explanation + next steps
- CTA button to populate

## 🎯 Conversion Optimization

### CTA Button Placement
- Primary CTA above fold on landing
- Sticky CTA for mobile (if relevant)
- Secondary CTAs in logical flow
- Consistent button sizing (48px height)

### Form Optimization
- Progressive disclosure (show fields as needed)
- Clear labels and help text
- Pre-fill sensible defaults
- Show progress indicator for long forms

### Feedback Loops
- Inline validation feedback
- Success messages after submission
- Error recovery instructions
- Undo options where applicable

## 🌙 Dark Mode (Future)

### Color Scheme
- Background: #111827 (dark gray)
- Surface: #1f2937 (lighter gray)
- Text: #f9fafb (off white)
- Accent: #3b82f6 (brighter blue)

### Toggle
- System preference detection
- Manual toggle in settings
- Preference persisted in localStorage

## 📈 Performance Optimization

### Code Splitting
- Route-based splitting
- Component lazy loading
- Vendor bundle optimization

### Image Optimization
- WebP format with fallbacks
- Responsive image sizing
- Lazy loading for below-fold images

### CSS/JS
- Minification
- Tree shaking unused code
- Critical CSS inlined
- Deferred non-critical scripts

## 🧪 Component States

### Form Fields
1. Empty (placeholder visible)
2. Focused (blue outline)
3. Filled (with value)
4. Error (red outline + message)
5. Disabled (gray, cursor not-allowed)
6. Success (green checkmark)

### Buttons
1. Default
2. Hover (darker/lighter shade)
3. Active/Pressed (inset shadow)
4. Disabled (opacity reduced)
5. Loading (spinner overlay)

### Cards
1. Idle
2. Hover (shadow increase)
3. Active (border highlight)
4. Loading (skeleton)
5. Error (red border)

## 📱 Mobile UX Specifics

- Bottom navigation for primary actions
- Larger touch targets (minimum 44x44px)
- Reduced column counts (1-2 columns max)
- Simplified navigation (hamburger menu)
- Full-width buttons for mobile
- Modal bottom sheets instead of centered modals
- Swipe navigation gestures
- Mobile-first form design

## 🎓 Onboarding

### First-Time User
1. Welcome screen
2. Feature tour (optional)
3. Account setup
4. First claim walk-through
5. Success celebration

### Returning User
- Dashboard landing
- New features highlight
- Seasonal promotions

---

**Design System Version**: 1.0.0  
**Last Updated**: February 2026  
**Maintainer**: Design Team
