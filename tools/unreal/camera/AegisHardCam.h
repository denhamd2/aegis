// Read-only framing policy for the Unreal match director. All distances are cm.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>

namespace AegisHardCam
{
constexpr double Pi = 3.141592653589793;
constexpr double BaseVerticalFov = 17.0;
constexpr double BasePitch = 4.7;
constexpr double BaseHeight = 145.0;
constexpr double NearDolly = 740.0;
constexpr double WideDolly = 930.0;
constexpr double MaxDolly = 2600.0;
constexpr double MaxVerticalFov = 32.0;
constexpr double FramePadding = 0.92;

struct Point
{
    double Lateral;
    double Depth;
    double Height;
};

struct View
{
    double Lateral = 0.0;
    double Distance = NearDolly; // Eye depth is -Distance, origin is mat center.
    double Height = BaseHeight;
    double PitchDown = BasePitch;
    double VerticalFov = BaseVerticalFov;
    bool HasCoverage = false;
};

enum class Coverage
{
    Ring,
    ApronOrFloor,
    Elevated, // Approach to a dive, ladder, cell wall, or cell roof.
};

inline double Radians(double Degrees)
{
    return Degrees * Pi / 180.0;
}

inline double HorizontalFov(double VerticalFov, double AspectRatio)
{
    return 2.0 * std::atan(std::tan(Radians(VerticalFov) * 0.5) * AspectRatio) * 180.0 / Pi;
}

struct Projection
{
    double Forward;
    double X;
    double Y;
};

inline Projection Project(const View& Shot, Point Subject, double AspectRatio)
{
    const double Cos = std::cos(Radians(Shot.PitchDown));
    const double Sin = std::sin(Radians(Shot.PitchDown));
    const double Depth = Subject.Depth + Shot.Distance;
    const double Height = Subject.Height - Shot.Height;
    const double Forward = Depth * Cos - Height * Sin;
    const double Tangent = std::tan(Radians(Shot.VerticalFov) * 0.5);
    if (Forward <= 20.0)
        return {Forward, 0.0, 0.0};
    return {Forward, (Subject.Lateral - Shot.Lateral) / (Forward * Tangent * AspectRatio),
        (Depth * Sin + Height * Cos) / (Forward * Tangent)};
}

inline bool Covers(const View& Shot, const Point* Points, std::size_t Count, double AspectRatio)
{
    for (std::size_t Index = 0; Index < Count; ++Index)
    {
        const Projection Screen = Project(Shot, Points[Index], AspectRatio);
        if (!(Screen.Forward > 20.0 && std::abs(Screen.X) <= FramePadding &&
              std::abs(Screen.Y) <= FramePadding))
            return false;
    }
    return true;
}

inline View Frame(const Point* Points, std::size_t Count, double AspectRatio,
    Coverage Context, const View* Previous = nullptr, double DeltaSeconds = 0.0)
{
    // The caller supplies all visible corners to protect, including a fall's
    // destination or the referee's hand when either is part of the shot.
    View Result = Previous ? *Previous : View{};
    if (!Points || Count == 0 || !(AspectRatio > 0.0) || !std::isfinite(AspectRatio))
    {
        Result.HasCoverage = false;
        return Result;
    }

    Point Min = Points[0];
    Point Max = Points[0];
    for (std::size_t Index = 1; Index < Count; ++Index)
    {
        const Point& P = Points[Index];
        Min = {std::min(Min.Lateral, P.Lateral), std::min(Min.Depth, P.Depth),
            std::min(Min.Height, P.Height)};
        Max = {std::max(Max.Lateral, P.Lateral), std::max(Max.Depth, P.Depth),
            std::max(Max.Height, P.Height)};
    }
    const double MidLateral = (Min.Lateral + Max.Lateral) * 0.5;
    const double MidDepth = (Min.Depth + Max.Depth) * 0.5;
    const double MidHeight = (Min.Height + Max.Height) * 0.5;
    const bool OnMat = Context == Coverage::Ring;
    // A raised and steeper camera reads the roof surface during roof action.
    // Ring action retains the measured eye height and low downward tilt.
    const double DesiredPitch = Context == Coverage::Elevated ? 12.0 : BasePitch;
    const double DesiredDistance = std::clamp(NearDolly +
        0.48 * std::max(0.0, Max.Lateral - Min.Lateral - 140.0) -
        (OnMat ? 0.12 : 0.50) * MidDepth, NearDolly, WideDolly);

    const double Alpha = Previous ? 1.0 - std::exp(-7.0 * std::clamp(DeltaSeconds, 0.0, 0.25)) : 1.0;
    const auto Ease = [Alpha](double From, double To) { return From + (To - From) * Alpha; };
    const double SettledLateral = std::abs(Result.Lateral - MidLateral) < 12.0 ?
        Result.Lateral : MidLateral;
    Result.Lateral = Ease(Result.Lateral, SettledLateral);
    Result.Distance = Ease(Result.Distance, DesiredDistance);
    Result.PitchDown = Ease(Result.PitchDown, DesiredPitch);
    const auto HeightAtDolly = [=](double Distance)
    {
        if (OnMat)
            return BaseHeight;
        return std::max(85.0, MidHeight + (Distance + MidDepth) * std::tan(Radians(DesiredPitch)));
    };
    Result.Height = Ease(Result.Height, HeightAtDolly(Result.Distance));
    Result.VerticalFov = Ease(Result.VerticalFov, BaseVerticalFov);
    if (Covers(Result, Points, Count, AspectRatio))
    {
        Result.HasCoverage = true;
        return Result;
    }

    // Damping the motion is secondary to keeping the action in picture.
    // Correct the same shot before the director considers a cut.
    Result.PitchDown = DesiredPitch;
    const auto AtDistance = [&](double Distance)
    {
        View Candidate = Result;
        Candidate.Distance = Distance;
        Candidate.Height = HeightAtDolly(Distance);
        Candidate.HasCoverage = Covers(Candidate, Points, Count, AspectRatio);
        return Candidate;
    };
    View Closest = AtDistance(Result.Distance);
    if (Closest.HasCoverage)
        return Closest;

    View Furthest = AtDistance(MaxDolly);
    if (!Furthest.HasCoverage && Result.Lateral != MidLateral)
    {
        Result.Lateral = MidLateral;
        Closest = AtDistance(Result.Distance);
        if (Closest.HasCoverage)
            return Closest;
        Furthest = AtDistance(MaxDolly);
    }
    if (Furthest.HasCoverage)
    {
        // With fixed bearing, a centered rectangular target fits more easily
        // as distance increases. Find the first fit to within a few cm.
        while (Furthest.Distance - Closest.Distance > 3.0)
        {
            const View Middle = AtDistance((Closest.Distance + Furthest.Distance) * 0.5);
            if (Middle.HasCoverage)
                Furthest = Middle;
            else
                Closest = Middle;
        }
        return Furthest;
    }

    Result = Furthest;
    if (!OnMat)
    {
        // A split-height shot can contain a roof and the arena floor at once.
        // Keep the bearing and widen the lens only when the dolly runs out.
        while (Result.VerticalFov < MaxVerticalFov && !Result.HasCoverage)
        {
            Result.VerticalFov = std::min(MaxVerticalFov, Result.VerticalFov + 0.5);
            Result.HasCoverage = Covers(Result, Points, Count, AspectRatio);
        }
    }
    return Result;
}

struct Visibility
{
    bool OnAlternate = false;
    double ClearSeconds = 0.0;
};

// The director supplies collision and line-of-sight results for its authored
// same-side cameras. Brief obstructions do not move an established alternate
// back and forth. A blocked alternate can return immediately to a clear master.
inline Visibility RouteVisibility(Visibility State, bool MasterClear,
    bool SameSideAlternateClear, double DeltaSeconds)
{
    if (!MasterClear)
        return {SameSideAlternateClear, 0.0};
    if (!State.OnAlternate || !SameSideAlternateClear)
        return {};

    State.ClearSeconds += std::clamp(DeltaSeconds, 0.0, 0.25);
    return State.ClearSeconds >= 0.35 ? Visibility{} : State;
}

enum class Beat
{
    Ordinary,
    Signature,
    Finisher,
    LiveCount,
    MajorPropContact,
    LadderTopPose,
};

struct InsertRequest
{
    Beat Moment = Beat::Ordinary;
    bool CutsEnabled = false;
    bool CommittedOrVisibleCount = false;
    bool CandidateReadable = false;
    bool InputWindowActive = false;
    double RemainingSeconds = 0.0;
    double SecondsSinceLastInsert = 0.0;
    bool AlreadyCovered = false;
};

// The director supplies only current visible state. A result prediction
// should never be used to authorize a count insert.
inline bool MayInsert(const InsertRequest& Request)
{
    return Request.Moment != Beat::Ordinary && Request.CutsEnabled &&
        Request.CommittedOrVisibleCount && Request.CandidateReadable &&
        !Request.InputWindowActive && !Request.AlreadyCovered && Request.RemainingSeconds >= 0.9 &&
        Request.SecondsSinceLastInsert >= 4.0;
}
}
