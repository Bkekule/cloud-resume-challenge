import { type Ref } from "react";
import Button from "comps/Button";

interface ResumeHeaderProps {
  name: string;
  specialization: string;
  tagline: string;
  handleSidebar: () => void;
  sidebarOpen: boolean;
  sidebarButtonRef: Ref<HTMLButtonElement>;
  sidebarID: string;
  showSidebarButton: boolean;
}

export default function Header(props: ResumeHeaderProps) {
  return (
    <div className="header">
      {props.showSidebarButton && (
        <Button
          className="open-sidebar"
          type="button"
          ariaControls={props.sidebarID}
          onClick={props.handleSidebar}
          ref={props.sidebarButtonRef}
          icon={<span>☰</span>}
          ariaLabel="Open sidebar"
        />
      )}

      <div className="title-row">
        <h1>{props.name}</h1>
        <div className="specialization">{props.specialization}</div>
        <div className="tagline">{props.tagline}</div>
      </div>
    </div>
  );
}
