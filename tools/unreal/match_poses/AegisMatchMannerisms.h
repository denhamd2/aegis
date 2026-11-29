#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>

namespace AegisMatch
{
enum class Wrestler { Roman, Cody };
enum class Beat { Reset, Control, NearFall, Rally, Signature, BionicElbow, Victory };
enum class Stage { Opening, Heat, Comeback, Finish };
enum class Gesture : std::size_t
{
    RomanGlove, RomanBeckon, RomanCount, RomanFist, RomanVictory,
    CodyNod, CodyRally, CodyCount, CodyDusty, CodyVictory,
    Count,
};

struct Pose
{
    Gesture Id;
    const char* Clip;
    unsigned Ticks;
    bool Taunt;
};

constexpr std::array<Pose, static_cast<std::size_t>(Gesture::Count)> Poses{{
    {Gesture::RomanGlove,   "Roman_Match_Glove_Reset",  34, false},
    {Gesture::RomanBeckon,  "Roman_Match_Beckon",       54, true},
    {Gesture::RomanCount,   "Roman_Match_Count_Glance", 44, false},
    {Gesture::RomanFist,    "Roman_Match_Fist_Set",     26, false},
    {Gesture::RomanVictory, "Roman_Victory_Fist",      132, false},
    {Gesture::CodyNod,      "Cody_Match_Breath_Nod",    34, false},
    {Gesture::CodyRally,    "Cody_Match_Crowd_Rally",   58, true},
    {Gesture::CodyCount,    "Cody_Match_Count_Reset",   42, false},
    {Gesture::CodyDusty,    "Cody_Match_Dusty_Glance",  40, false},
    {Gesture::CodyVictory,  "Cody_Victory_Rally",      132, false},
}};

constexpr const Pose& For(Gesture Id) { return Poses[static_cast<std::size_t>(Id)]; }

struct PoseWindow
{
    Wrestler Who;
    Beat When;
    Stage Phase;
    std::uint64_t Event;
    std::uint64_t Tick;
    unsigned SafeTicks;
    bool FreeOnGround;
    bool CommitOrCoverDue;
    bool TauntAllowed;
    bool SetupClipHasGesture;
};

class Mannerisms
{
public:
    const Pose* Select(const PoseWindow& W) const
    {
        if (W.Event == 0 || W.Event <= LastEvent || !W.FreeOnGround || W.CommitOrCoverDue ||
            W.When == Beat::Victory)
            return nullptr;
        Gesture Id = Gesture::Count;
        if (W.Who == Wrestler::Roman)
        {
            switch (W.When)
            {
            case Beat::Reset:     Id = Gesture::RomanGlove; break;
            case Beat::Control:   if (W.Phase == Stage::Heat) Id = Gesture::RomanBeckon; break;
            case Beat::NearFall:  Id = Gesture::RomanCount; break;
            case Beat::Signature: if (!W.SetupClipHasGesture) Id = Gesture::RomanFist; break;
            default: break;
            }
        }
        else
        {
            switch (W.When)
            {
            case Beat::Reset:       Id = Gesture::CodyNod; break;
            case Beat::Rally:       if (W.Phase == Stage::Comeback) Id = Gesture::CodyRally; break;
            case Beat::NearFall:    Id = Gesture::CodyCount; break;
            case Beat::BionicElbow: Id = Gesture::CodyDusty; break;
            default: break;
            }
        }
        if (Id == Gesture::Count)
            return nullptr;
        const auto& Candidate = For(Id);
        const auto Index = static_cast<std::size_t>(Id);
        const unsigned Cooldown = Played[Index] ? 720 : 0;
        if (W.SafeTicks < Candidate.Ticks + 8 || (Candidate.Taunt && !W.TauntAllowed) ||
            (LastEvent && (W.Tick < LastStart || W.Tick - LastStart < 210)) ||
            (Cooldown && (W.Tick < Seen[Index] || W.Tick - Seen[Index] < Cooldown)))
            return nullptr;
        return &Candidate;
    }

    // Record the event only when the existing native pose state accepts it.
    void Started(const Pose& Accepted, const PoseWindow& W)
    {
        LastEvent = W.Event;
        LastStart = W.Tick;
        const auto Index = static_cast<std::size_t>(Accepted.Id);
        Seen[Index] = W.Tick;
        Played[Index] = true;
    }

private:
    std::array<std::uint64_t, Poses.size()> Seen{};
    std::array<bool, Poses.size()> Played{};
    std::uint64_t LastStart = 0;
    std::uint64_t LastEvent = 0;
};

constexpr const Pose* Winner(Wrestler Who, bool FinishConfirmed)
{
    if (!FinishConfirmed)
        return nullptr;
    return &For(Who == Wrestler::Roman ? Gesture::RomanVictory : Gesture::CodyVictory);
}

struct MoveUse
{
    unsigned LegalWindows = 0;
    unsigned Attempts = 0;
    unsigned Lands = 0;
};

// The native selector checks route, phase, reach and meter before applying
// this bounded weight. Track per move on the existing decision/contact events.
inline double VarietyWeight(const MoveUse& Use, bool Legal, bool InRecentHistory)
{
    if (!Legal)
        return 0.0;
    const double Exposure = Use.Attempts == 0 && Use.LegalWindows > 0 ? 1.40 : 1.0;
    const double Repeat = 1.0 / (1.0 + 0.25 * std::min(Use.Lands, 4u) +
        0.06 * std::min(Use.Attempts, 5u));
    return Exposure * Repeat * (InRecentHistory ? 0.70 : 1.0);
}
}
