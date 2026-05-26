import { NavLink } from "react-router-dom";
import { ChevronRight } from "lucide-react";

interface ProjectTextProps {
  title: string;
  description: string;
  handle: string;
}

export function ProjectText(props: ProjectTextProps) {
  return (
    <>
      <h2>{props.title}</h2>
      <p>{props.description}</p>
      <NavLink
        key={props.handle}
        to={`/projects/${props.handle}`}
        state={{ project: props }}
      >
        Learn More <ChevronRight />
      </NavLink>
    </>
  );
}

interface ProjectItemProps {
  handle: string;
  title: string;
  description: string;
  thumbnail: string;
  phone: boolean;
}

export default function ProjectItem(props: ProjectItemProps) {
  return (
    <article className={props.handle}>
      {!props.phone ? (
        <div className="text-not-phone">
          <ProjectText {...props} />
        </div>
      ) : (
        <ProjectText {...props} />
      )}
      <img
        src={props.thumbnail}
        alt={props.title + " Project"}
        title={props.title + " Project Image"}
      />
    </article>
  );
}
