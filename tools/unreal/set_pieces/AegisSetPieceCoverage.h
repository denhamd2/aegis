#pragma once

#include "../camera/AegisHardCam.h"

#include <array>
#include <cstdint>
#include <optional>

namespace AegisSetPieces
{
using AegisHardCam::Point;
using AegisHardCam::View;

enum class LadderSide : std::size_t { Front, Back };
constexpr int RungCount = 9;
constexpr int LastSharedRung = 5;
constexpr std::uint64_t PoseTicks = 60;

struct LadderRoute
{
    Point Mount;
    std::array<Point, RungCount> Treads; // Bottom to top, in cm in the ladder's own frame.
};

inline bool Finite(Point P)
{
    return std::isfinite(P.Lateral) && std::isfinite(P.Depth) && std::isfinite(P.Height);
}

inline bool RoutesValid(const std::array<LadderRoute, 2>& Routes)
{
    if (!(Routes[0].Mount.Depth < 0.0 && Routes[1].Mount.Depth > 0.0))
        return false;
    for (std::size_t Side = 0; Side < Routes.size(); ++Side)
    {
        const auto& Route = Routes[Side];
        if (!Finite(Route.Mount))
            return false;
        double LastHeight = Route.Mount.Height;
        double LastDepth = std::abs(Route.Mount.Depth);
        const double Sign = Side == 0 ? -1.0 : 1.0;
        for (Point Tread : Route.Treads)
        {
            const double Depth = Sign * Tread.Depth;
            if (!Finite(Tread) || Tread.Height <= LastHeight || Depth <= 0.0 || Depth >= LastDepth)
                return false;
            LastHeight = Tread.Height;
            LastDepth = Depth;
        }
    }
    return true;
}

inline Point FootTarget(const LadderRoute& Route, double Rung)
{
    if (!std::isfinite(Rung))
        return Route.Mount;
    const double Progress = std::clamp(Rung, 0.0, static_cast<double>(RungCount));
    const auto Lower = static_cast<std::size_t>(Progress);
    const auto& A = Lower == 0 ? Route.Mount : Route.Treads[Lower - 1];
    if (Lower == Route.Treads.size())
        return A;
    const auto& B = Route.Treads[Lower];
    const double Alpha = Progress - static_cast<double>(Lower);
    return {A.Lateral + (B.Lateral - A.Lateral) * Alpha,
            A.Depth + (B.Depth - A.Depth) * Alpha,
            A.Height + (B.Height - A.Height) * Alpha};
}

// The caller checks reach and sweep on the indicated side. A busy route does
// not redirect a wrestler through the frame to the side at their back.
inline std::optional<LadderSide> ApproachSide(Point LocalPosition)
{
    if (!Finite(LocalPosition) || LocalPosition.Depth == 0.0)
        return std::nullopt;
    return LocalPosition.Depth < 0.0 ? LadderSide::Front : LadderSide::Back;
}

struct Lease
{
    std::uint64_t Owner = 0;
    std::uint64_t Serial = 0;
    LadderSide Side = LadderSide::Front;
    explicit operator bool() const { return Owner != 0 && Serial != 0; }
};

// One instance per open ladder. Simulated on the same authority and 60 Hz
// clock as climbing. Lease serials disarm callbacks from interrupted climbs.
class LadderOccupancy
{
public:
    Lease Reserve(LadderSide Side, std::uint64_t Owner)
    {
        const auto Index = static_cast<std::size_t>(Side);
        auto& Slot = Routes[Index];
        if (Owner == 0 || Routes[1 - Index].Ticket.Owner == Owner)
            return {};
        if (Slot.Ticket)
            return Slot.Ticket.Owner == Owner ? Slot.Ticket : Lease{};
        Slot.Ticket = {Owner, ++Serial, Side};
        return Slot.Ticket;
    }

    std::optional<int> CommitRung(Lease Ticket, int DesiredRung)
    {
        if (!Holds(Ticket))
            return std::nullopt;
        const auto Index = static_cast<std::size_t>(Ticket.Side);
        auto& Slot = Routes[Index];
        const int Limit = Routes[1 - Index].Rung > LastSharedRung ? LastSharedRung : RungCount;
        Slot.Rung = std::clamp(DesiredRung, 0, Limit);
        if (Slot.Rung != RungCount)
            Slot.Posing = false;
        return Slot.Rung;
    }

    bool StartPose(Lease Ticket, std::uint64_t Now)
    {
        if (!Holds(Ticket))
            return false;
        auto& Slot = Routes[static_cast<std::size_t>(Ticket.Side)];
        if (Slot.Rung != RungCount || Slot.PoseUsed)
            return false;
        Slot.Posing = Slot.PoseUsed = true;
        Slot.PoseStart = Now;
        return true;
    }

    bool PoseActive(Lease Ticket, std::uint64_t Now) const
    {
        if (!Holds(Ticket))
            return false;
        const auto& Slot = Routes[static_cast<std::size_t>(Ticket.Side)];
        return Slot.Posing && Now >= Slot.PoseStart && Now - Slot.PoseStart < PoseTicks;
    }

    void StopPose(Lease Ticket)
    {
        if (Holds(Ticket))
            Routes[static_cast<std::size_t>(Ticket.Side)].Posing = false;
    }

    void Release(Lease Ticket)
    {
        if (Holds(Ticket))
            Routes[static_cast<std::size_t>(Ticket.Side)] = {};
    }

    void Reset() { Routes = {}; }

private:
    struct Occupant
    {
        Lease Ticket;
        int Rung = 0;
        bool PoseUsed = false;
        bool Posing = false;
        std::uint64_t PoseStart = 0;
    };

    bool Holds(Lease Ticket) const
    {
        if (!Ticket)
            return false;
        const auto& Held = Routes[static_cast<std::size_t>(Ticket.Side)].Ticket;
        return Ticket.Owner == Held.Owner && Ticket.Serial == Held.Serial;
    }

    std::array<Occupant, 2> Routes{};
    std::uint64_t Serial = 0;
};

struct Footprint
{
    double HalfWidth;
    double HalfDepth;
};

inline bool BelowLadder(Point Target, Footprint Body, Footprint Ladder)
{
    return std::abs(Target.Lateral) <= Ladder.HalfWidth + Body.HalfWidth &&
        std::abs(Target.Depth) <= Ladder.HalfDepth + Body.HalfDepth;
}

struct AerialMove
{
    std::uint64_t Id;
    int TakeoffTick;
    int ContactTick;
    int EndTick;
    double MinReach;
    double MaxReach;
    bool EnabledOnLadder;
    bool BothRolesReady;
};

struct LandingLane
{
    Point Target;
    double Reach;
    bool LandingAndApproachClear;
    bool DragSweepClear;
};

inline std::uint64_t SelectAerial(const LandingLane& Lane, const AerialMove* Moves, std::size_t Count)
{
    if (!Lane.LandingAndApproachClear || Lane.Reach <= 0.0 || !Moves)
        return 0;
    // The caller supplies the requested move first, or the AI's roster order.
    // A missing pair or flight clock never falls back to a generic jump hit.
    for (std::size_t Index = 0; Index < Count; ++Index)
    {
        const auto& Move = Moves[Index];
        if (Move.Id && Move.EnabledOnLadder && Move.BothRolesReady && Move.TakeoffTick >= 0 &&
            Move.TakeoffTick < Move.ContactTick && Move.ContactTick < Move.EndTick &&
            Lane.Reach >= Move.MinReach && Lane.Reach <= Move.MaxReach)
            return Move.Id;
    }
    return 0;
}

enum class DiveSetup { Blocked, ClimbOrLaunch, DragBeforeClimb };
struct DivePlan
{
    DiveSetup Action = DiveSetup::Blocked;
    std::uint64_t Move = 0;
    Point Landing{};
};

// Evaluate on the ground before taking the ladder lease, and again at launch
// with CanDrag=false. Lanes are swept by the caller on the active ring/floor.
inline DivePlan PlanDive(bool TargetIsDown, bool CanDrag, Footprint Body, Footprint Ladder,
                         const LandingLane& Current, const LandingLane* DragLanes, std::size_t LaneCount,
                         const AerialMove* Moves, std::size_t MoveCount)
{
    if (!TargetIsDown || !Finite(Current.Target) ||
        !(Body.HalfWidth > 0.0 && Body.HalfDepth > 0.0 && Ladder.HalfWidth > 0.0 && Ladder.HalfDepth > 0.0))
        return {};
    if (!BelowLadder(Current.Target, Body, Ladder))
    {
        const auto Move = SelectAerial(Current, Moves, MoveCount);
        return Move ? DivePlan{DiveSetup::ClimbOrLaunch, Move, Current.Target} : DivePlan{};
    }
    if (!CanDrag || !DragLanes)
        return {};

    DivePlan Best;
    double BestDistance = 0.0;
    for (std::size_t Index = 0; Index < LaneCount; ++Index)
    {
        const auto& Lane = DragLanes[Index];
        if (!Lane.DragSweepClear || !Finite(Lane.Target) ||
            std::abs(Lane.Target.Height - Current.Target.Height) > 5.0 ||
            BelowLadder(Lane.Target, Body, Ladder))
            continue;
        const auto Move = SelectAerial(Lane, Moves, MoveCount);
        const double Distance = std::hypot(Lane.Target.Lateral - Current.Target.Lateral,
                                           Lane.Target.Depth - Current.Target.Depth);
        if (Move && (!Best.Move || Distance < BestDistance))
        {
            Best = {DiveSetup::DragBeforeClimb, Move, Lane.Target};
            BestDistance = Distance;
        }
    }
    return Best;
}

// Blend out the additional launch height with no change to the source's
// vertical velocity at takeoff or impact. Apply only to the attacking role.
inline double ExtraFlightHeight(double LadderHeight, double SourceLaunchHeight, double FlightProgress)
{
    if (!std::isfinite(LadderHeight) || !std::isfinite(SourceLaunchHeight) || !std::isfinite(FlightProgress))
        return 0.0;
    const double T = std::clamp(FlightProgress, 0.0, 1.0);
    return (LadderHeight - SourceLaunchHeight) * (1.0 - T * T * (3.0 - 2.0 * T));
}

enum class PropBeat { TableBreak, LadderTopPose };

// Points include both bodies and the relevant prop bounds. All points use
// the active hard-camera basis. Framing stays on its side of the action.
inline View FrameInsert(PropBeat Beat, const View& Master, const Point* Points,
                        std::size_t Count, double AspectRatio)
{
    View Candidate = Master;
    Candidate.HasCoverage = false;
    if (!Points || Count < 2 || !std::isfinite(AspectRatio) || AspectRatio <= 0.0 ||
        !std::isfinite(Master.Distance) || Master.Distance <= 0.0)
        return Candidate;

    Point Low = Points[0];
    Point High = Points[0];
    for (std::size_t I = 0; I < Count; ++I)
    {
        const auto P = Points[I];
        if (!Finite(P))
            return Candidate;
        Low = {std::min(Low.Lateral, P.Lateral), std::min(Low.Depth, P.Depth), std::min(Low.Height, P.Height)};
        High = {std::max(High.Lateral, P.Lateral), std::max(High.Depth, P.Depth), std::max(High.Height, P.Height)};
    }
    Candidate.Lateral = (Low.Lateral + High.Lateral) * 0.5;
    const double MidDepth = (Low.Depth + High.Depth) * 0.5;
    const double MidHeight = (Low.Height + High.Height) * 0.5;
    Candidate.PitchDown = Beat == PropBeat::TableBreak ? 16.0 : 9.0;
    Candidate.VerticalFov = 20.0;

    // A wide event remains on the tracking master if a closer view cannot
    // hold the protected points with margin.
    for (int Percent : {58, 66, 74, 82})
    {
        const double Depth = (Master.Distance + MidDepth) * (static_cast<double>(Percent) / 100.0);
        Candidate.Distance = Depth - MidDepth;
        if (Depth <= 20.0 || Candidate.Distance < 180.0)
            continue;
        Candidate.Height = MidHeight + Depth * std::tan(AegisHardCam::Radians(Candidate.PitchDown));
        if (AegisHardCam::Covers(Candidate, Points, Count, AspectRatio))
        {
            Candidate.HasCoverage = true;
            return Candidate;
        }
    }
    Candidate = Master;
    Candidate.HasCoverage = false;
    return Candidate;
}

inline bool CanStartInsert(PropBeat Beat, bool ContactOrPoseConfirmed, bool LineOfSightClear,
                           const View& Frame, AegisHardCam::InsertRequest Policy)
{
    Policy.Moment = Beat == PropBeat::TableBreak ? AegisHardCam::Beat::MajorPropContact :
        AegisHardCam::Beat::LadderTopPose;
    Policy.CommittedOrVisibleCount = ContactOrPoseConfirmed;
    Policy.CandidateReadable = Frame.HasCoverage && LineOfSightClear;
    return AegisHardCam::MayInsert(Policy);
}
}
