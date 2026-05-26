import { type Ref, type ReactNode } from "react";

interface ButtonProps {
  type?: "button" | "submit" | "reset";
  onClick?: () => void;
  ariaLabel?: string;
  ariaControls?: string;
  className?: string;
  ref?: Ref<HTMLButtonElement>;
  icon?: ReactNode;
}

export default function Button(props: ButtonProps) {
  return (
    <button
      type={props.type}
      onClick={props.onClick}
      aria-label={props.ariaLabel}
      aria-controls={props.ariaControls}
      className={props.className}
      ref={props.ref}
    >
      <span aria-hidden>{props.icon}</span>
    </button>
  );
}
