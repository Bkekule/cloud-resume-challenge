import { useMediaQuery } from "comps/Utils";
import ProjectItem from "comps/projects/ProjectItem";
import "css/pages/projects.css";
import projectsData from "data/projectsData.json";

export default function ProjectsPage() {
  const isPhone = useMediaQuery("(max-width: 768px)");

  return (
    <div className="container">
      {projectsData.map((item: { handle: string; title: string; description: string; thumbnail: string }) => (
        <ProjectItem key={item.handle} {...item} phone={isPhone} />
      ))}
    </div>
  );
}
