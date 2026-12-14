import { useEffect, useState } from "react";
import { getEmployee } from "../services/authApi";

type Props = {
  email: string;
  onSignOut?: () => void;
};

export default function EmployeeProfile({
  email,
  onSignOut
}: Props) {

  const [department, setDepartment] =
    useState("Loading...");

  useEffect(() => {
    let active = true;

    getEmployee()
      .then((employee) => {
        if (active) {
          setDepartment(employee.department);
        }
      })
      .catch(() => {
        if (active) {
          setDepartment("Unavailable");
        }
      });

    return () => {
      active = false;
    };
  }, []);

  return (

    <div className="border-t border-slate-800 pt-4">

      <p className="text-white font-semibold">
        Employee
      </p>

      <p className="text-xs text-slate-400 break-all">
        {email}
      </p>

      <p className="text-sm text-indigo-400
                    capitalize mt-1">
        {department} Department
      </p>

      <button
        onClick={onSignOut}
        className="mt-3 w-full rounded-lg
                   bg-slate-800 hover:bg-red-700
                   text-white py-2"
      >
        Sign Out
      </button>

    </div>
  );
}