// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Collectible {
    struct TokenOwnership {
        address addr;
        uint64 startTimestamp;
    }

    address public immutable minter;
    mapping(uint256 => TokenOwnership) internal _ownerships;
    mapping(address => uint256) public balanceOf;
    mapping(uint256 => address) public getApproved;
    mapping(address => mapping(address => bool)) public isApprovedForAll;

    constructor() {
        minter = msg.sender;
    }

    function mint(address to, uint256 tokenId) external {
        require(msg.sender == minter);
        require(_ownerships[tokenId].addr == address(0));
        _ownerships[tokenId] = TokenOwnership(to, uint64(block.timestamp));
        balanceOf[to] += 1;
    }

    function ownerOf(uint256 tokenId) external view returns (address) {
        return _ownerships[tokenId].addr;
    }

    function approve(address to, uint256 tokenId) external {
        require(msg.sender == _ownerships[tokenId].addr);
        getApproved[tokenId] = to;
    }

    function setApprovalForAll(address operator, bool approved) external {
        isApprovedForAll[msg.sender][operator] = approved;
    }

    function transferFrom(address from, address to, uint256 tokenId) external {
        _transfer(from, to, tokenId);
    }

    function _transfer(address from, address to, uint256 tokenId) private {
        TokenOwnership memory prevOwnership = _ownerships[tokenId];
        bool isApprovedOrOwner = (msg.sender == prevOwnership.addr || getApproved[tokenId] == msg.sender || isApprovedForAll[prevOwnership.addr][msg.sender]);
        require(isApprovedOrOwner, "caller is not owner nor approved");
        require(prevOwnership.addr == from, "transfer from incorrect owner");
        require(to != address(0), "transfer to the zero address");

        _approve(address(0), tokenId, prevOwnership.addr);

        balanceOf[from] -= 1;
        balanceOf[to] += 1;
        _ownerships[tokenId] = TokenOwnership(to, uint64(block.timestamp));
    }

    function _approve(address to, uint256 tokenId, address) private {
        getApproved[tokenId] = to;
    }
}
