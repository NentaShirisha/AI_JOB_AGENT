export interface CandidateSkill {
  id?: number;
  skill: string;
  category: string;
  proficiency: string;
}

export interface Experience {
  id?: number;
  company: string;
  designation: string;
  start_date: string | null;
  end_date: string | null;
  description: string;
  technologies: string[];
}

export interface Education {
  id?: number;
  degree: string;
  institution: string;
  specialization: string;
  start_year: number | null;
  end_year: number | null;
}

export interface Candidate {
  id: number;
  full_name: string;
  email: string;
  phone: string;
  location: string;
  linkedin_url: string;
  github_url: string;
  portfolio_url: string;
  years_of_experience: string | null;
  current_designation: string;
  current_company: string;
  skills: CandidateSkill[];
  experiences: Experience[];
  education: Education[];
  created_at: string;
  updated_at: string;
}
