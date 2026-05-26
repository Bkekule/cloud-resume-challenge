import { useMediaQuery } from "comps/Utils";
import Button from "comps/Button";
import ResumeHeader from "comps/resume/Header";
import Intro from "comps/resume/Intro";
import SideBar from "comps/resume/SideBar";
import Content from "comps/resume/Content";
import "css/pages/resume.css";
import resumeData from "data/ResumeData";
import { createFocusTrap } from "focus-trap";
import { useEffect, useRef, useState } from "react";

export default function ResumePage() {
  const isPhone = useMediaQuery("(max-width: 768px)");
  const isPrinting = useMediaQuery("print");
  // Treat as desktop during print so the full layout renders on paper,
  // even if the viewport is phone-sized (e.g. print preview on mobile).
  const effectiveIsPhone = isPhone && !isPrinting;
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const sidebarRef = useRef<HTMLElement>(null);
  const sidebarButtonRef = useRef<HTMLButtonElement>(null);
  const trap = useRef<ReturnType<typeof createFocusTrap> | null>(null);

  const tabAbleSelectors = [
    "a[href]",
    "area[href]",
    "button:not([disabled])",
    'input:not([disabled]):not([type="hidden"])',
    "select:not([disabled])",
    "textarea:not([disabled])",
    '[tabindex]:not([tabindex="-1"])',
  ];

  // Handle body overflow when sidebar is open on phone
  useEffect(() => {
    if (effectiveIsPhone && sidebarOpen) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "";
    }
    return () => {
      document.body.style.overflow = "";
    };
  }, [effectiveIsPhone, sidebarOpen]);

  // Two-stage Escape: first press blurs the focused element (e.g. a link inside
  // the sidebar), second press closes the sidebar. This avoids jarring dismissal
  // when the user just wants to deselect an interactive element.
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;

      const active = document.activeElement;
      if (active && active !== document.body && (active as HTMLElement).blur) {
        (active as HTMLElement).blur();
        return;
      }

      if (effectiveIsPhone && sidebarOpen) {
        setSidebarOpen(false);
      }
    };

    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [effectiveIsPhone, sidebarOpen]);

  useEffect(() => {
    if (!effectiveIsPhone) return;

    if (trap.current) {
      trap.current.deactivate();
      trap.current = null;
    }

    if (sidebarOpen && sidebarRef.current) {
      trap.current = createFocusTrap(sidebarRef.current, {
        // Focus the first interactive element inside the sidebar; fall back to
        // the sidebar container itself so the trap always has a valid target.
        initialFocus: () => {
          const tabAbleElt = sidebarRef.current!.querySelector(
            tabAbleSelectors.join(",")
          );
          return (tabAbleElt as HTMLElement) || sidebarRef.current!;
        },
        returnFocusOnDeactivate: true,
        // Return focus to the toggle button that opened the sidebar.
        setReturnFocus: () => sidebarButtonRef.current!,
        // Escape is handled manually in the keydown effect above (two-stage logic).
        escapeDeactivates: false,
      });
      trap.current.activate();
    }

    return () => {
      if (trap.current) {
        trap.current.deactivate();
        trap.current = null;
      }
    };
  }, [effectiveIsPhone, sidebarOpen]);

  // Auto-close sidebar when the viewport grows past the phone breakpoint
  // (e.g. device rotation or window resize) to avoid stale overlay state.
  useEffect(() => {
    if (!isPhone && sidebarOpen) {
      setSidebarOpen(false);
    }
  }, [isPhone]);

  const handleSidebar = () => {
    setSidebarOpen((prev) => !prev);
  };

  const sidebarID = "resume-sidebar";

  // Phone view with sidebar open - show only sidebar with close button
  if (effectiveIsPhone && sidebarOpen) {
    return (
      <div className="container">
        <div className="main sidebar-open">
          <aside
            className="sidebar"
            id={sidebarID}
            aria-hidden={false}
            tabIndex={-1}
            ref={sidebarRef}
          >
            <Button
              type="button"
              onClick={handleSidebar}
              className="close-sidebar"
              icon={<span>✕</span>}
              ariaLabel="Close sidebar"
            />
            <SideBar {...resumeData.sidebar} />
          </aside>
        </div>
      </div>
    );
  }

  // Normal view (phone without sidebar, or larger screen)
  return (
    <div className="container">
      <ResumeHeader
        {...resumeData.header}
        handleSidebar={handleSidebar}
        sidebarOpen={sidebarOpen}
        sidebarButtonRef={sidebarButtonRef}
        sidebarID={sidebarID}
        showSidebarButton={effectiveIsPhone}
      />
      <Intro {...resumeData} />
      <div className="main">
        <aside
          className="sidebar"
          id={sidebarID}
          aria-hidden={effectiveIsPhone}
          tabIndex={-1}
          ref={sidebarRef}
        >
          <SideBar {...resumeData.sidebar} />
        </aside>
        <aside className="content">
          <Content {...resumeData} />
        </aside>
      </div>
    </div>
  );
}
