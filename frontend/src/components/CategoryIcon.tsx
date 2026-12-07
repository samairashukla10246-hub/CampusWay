import {
  BedDouble,
  BookOpen,
  Building,
  Compass,
  DoorOpen,
  Dumbbell,
  GraduationCap,
  HeartPulse,
  Landmark,
  MapPin,
  Utensils,
} from "lucide-react";

export function CategoryIcon({ category, size = 17 }: { category: string; size?: number }) {
  const key = category.toLowerCase();
  if (key.includes("librar")) return <BookOpen size={size} aria-hidden="true" />;
  if (key.includes("academ") || key.includes("lecture"))
    return <GraduationCap size={size} aria-hidden="true" />;
  if (key.includes("depart") || key.includes("lab"))
    return <Building size={size} aria-hidden="true" />;
  if (key.includes("admin")) return <Landmark size={size} aria-hidden="true" />;
  if (key.includes("din") || key.includes("cafe") || key.includes("mess"))
    return <Utensils size={size} aria-hidden="true" />;
  if (key.includes("health") || key.includes("medic"))
    return <HeartPulse size={size} aria-hidden="true" />;
  if (key.includes("hostel") || key.includes("resid") || key.includes("dorm"))
    return <BedDouble size={size} aria-hidden="true" />;
  if (key.includes("sport") || key.includes("gym"))
    return <Dumbbell size={size} aria-hidden="true" />;
  if (key.includes("entran") || key.includes("gate"))
    return <DoorOpen size={size} aria-hidden="true" />;
  if (key.includes("land")) return <Compass size={size} aria-hidden="true" />;
  return <MapPin size={size} aria-hidden="true" />;
}
