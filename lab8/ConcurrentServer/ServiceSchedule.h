#pragma once

#include <map>
#include <regex>
#include <sstream>
#include <string>
#include <utility>

using ServiceSchedule = std::map<std::string, std::pair<int, int>>;

inline bool ParseServiceSchedule(std::istream& input, ServiceSchedule& schedule)
{
	static const std::regex rule(
		R"(^\s*(ECHO|RAND|TIME)\s+([0-9]{1,2}):([0-9]{2})\s*-\s*([0-9]{1,2}):([0-9]{2})\s*$)");
	ServiceSchedule updated;
	std::string line;
	while (std::getline(input, line))
	{
		if (line.find_first_not_of(" \t\r") == std::string::npos)
			continue;
		std::smatch match;
		if (!std::regex_match(line, match, rule))
			return false;
		const int startHour = std::stoi(match[2]);
		const int startMinute = std::stoi(match[3]);
		const int endHour = std::stoi(match[4]);
		const int endMinute = std::stoi(match[5]);
		if (startHour >= 24 || endHour > 24 || startMinute >= 60 || endMinute >= 60 ||
			(endHour == 24 && endMinute != 0))
			return false;
		const int start = startHour * 60 + startMinute;
		const int end = endHour * 60 + endMinute;
		if (start == end || !updated.emplace(match[1].str(), std::make_pair(start, end)).second)
			return false;
	}
	if (updated.empty())
		return false;
	schedule.swap(updated);
	return true;
}

inline bool ServiceIsOpen(const ServiceSchedule& schedule, const std::string& code, int minute)
{
	const auto window = schedule.find(code);
	if (window == schedule.end())
		return true;
	const int start = window->second.first;
	const int end = window->second.second;
	return start < end ? minute >= start && minute < end : minute >= start || minute < end;
}
